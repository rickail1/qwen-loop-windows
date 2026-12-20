"""Download public data into a fresh directory. No browser credentials or overwrite."""
import ctypes
import hashlib
import http.client
import ipaddress
import json
import os
from pathlib import Path
import socket
import ssl
import sys
from urllib.parse import urljoin, urlsplit, quote

def desktop():
    path = ctypes.create_unicode_buffer(260)
    if ctypes.windll.shell32.SHGetFolderPathW(None, 16, None, 0, path):
        raise OSError("无法定位桌面")
    return Path(path.value)

def component(name):
    if (not isinstance(name,str) or not 1 <= len(name) <= 90 or
        name[-1] in ". " or Path(name).is_reserved() or
        any(c in '<>:"/\\|?*' or ord(c)<32 or 0x202a<=ord(c)<=0x202e for c in name)):
        raise ValueError("请使用普通文件名，不含路径或特殊字符")
    return name

def request(url):
    for _ in range(6):
        u = urlsplit(url)
        if (len(url)>4096 or u.scheme!="https" or u.username is not None or
            not u.hostname or u.port not in (None,443) or "\\" in url):
            raise ValueError("只支持公开 HTTPS 直链")
        host = u.hostname.encode("idna").decode()
        addresses = socket.getaddrinfo(host,443,socket.AF_INET,socket.SOCK_STREAM)
        ips = [ipaddress.ip_address(item[4][0]) for item in addresses]
        if not ips or any(not ip.is_global or ip.is_multicast for ip in ips):
            raise ValueError("不支持本地或专用网络")
        # Connect to the checked address; authenticate TLS against the original name.
        conn = http.client.HTTPSConnection(host,timeout=15)
        with socket.create_connection((str(ips[0]),443),timeout=15) as sock:
            conn.sock = ssl.create_default_context().wrap_socket(sock,server_hostname=host)
        try:
            target = quote(u.path or "/", safe="/%:@!$&'()*+,;=-._~")
            if u.query:
                target += "?" + quote(u.query,safe="/%:@!$&'()*+,;=-._~?")
            conn.request("GET",target,headers={"Connection":"close"})
            response = conn.getresponse()
            if response.status in (301,302,303,307,308):
                url = urljoin(url,response.getheader("Location",""))
                response.close()
                continue
            if response.status!=200:
                response.close()
                raise ValueError(f"HTTP {response.status}")
            return response
        finally:
            conn.close()
    raise ValueError("重定向过多")

def workspace_file(thread, name):
    import uuid
    if str(uuid.UUID(thread)) != thread:
        raise ValueError("会话编号无效")
    root = Path(__file__).resolve().parents[1] / "Data/agent-workspace/threads" / thread
    path = root / component(name)
    if path.resolve(strict=True) != path or not path.is_file() or path.stat().st_nlink != 1:
        raise ValueError("只允许当前临时文件夹内的普通文件")
    stream = path.open("rb")
    stream.length = os.fstat(stream.fileno()).st_size
    return stream


def failure(error):
    # OS exceptions can contain absolute workspace and desktop paths.
    if isinstance(error, FileExistsError):
        return "目标已存在，未覆盖，请使用新名称"
    if isinstance(error, FileNotFoundError):
        return "文件或目录不存在，请核对工作区根目录中的文件名及桌面位置"
    if isinstance(error, OSError):
        return f"读写或连接失败（{type(error).__name__}，错误码 {error.errno}）"
    return str(error)[:180]


def download(data, parent, progress=None):
    files=data["files"]
    if not isinstance(files,list) or not 1<=len(files)<=100:
        raise ValueError("每批 1 至 100 个文件")
    names=[component(f["name"]) for f in files]
    if len(set(n.casefold() for n in names))!=len(names):
        raise ValueError("文件名重复")
    folder=parent/component(data["folder"])
    allowed={".jpg",".jpeg",".png",".webp",".gif",".pdf",".txt",".csv",".json",".md"}
    if any(Path(n).suffix.lower() not in allowed for n in names):
        raise ValueError("支持 JPG、PNG、WebP、GIF、PDF、TXT、CSV、MD 和 JSON")
    local = "thread" in data
    # Reserve before network access. Local batches may have no usable inputs.
    if not local:
        folder.mkdir()
    result={"directory":None if local else folder.name,"saved":[],"failed":[]}
    left=256*1024*1024
    seen={}
    for n,item in zip(names,files):
        try:
            with (workspace_file(data["thread"], n) if local else request(item["url"])) as response:
                size=response.length
                if size and size>min(left,64*1024*1024):
                    raise ValueError("文件过大")
                buf=bytearray()
                while chunk:=response.read(65536):
                    left-=len(chunk)
                    buf.extend(chunk)
                    if left<0 or len(buf)>64*1024*1024:
                        raise ValueError("超过下载容量")
                if not buf or (size is not None and size!=len(buf)):
                    raise ValueError("文件不完整")
                if not local and response.headers.get_content_type()=="text/html":
                    raise ValueError("收到网页，需文件直链")
            suffix=Path(n).suffix.lower()
            details={"name":n,"bytes":len(buf)}
            if suffix in (".jpg",".jpeg",".png",".webp",".gif"):
                from PIL import Image
                import io
                with Image.open(io.BytesIO(buf)) as image:
                    if image.format!=("JPEG" if suffix==".jpg" else suffix[1:].upper()):
                        raise ValueError("图片格式与扩展名不一致")
                    image.load()
                    details["size"]=image.size
            elif suffix==".pdf":
                if not buf.startswith(b"%PDF-"):
                    raise ValueError("无效 PDF")
            elif suffix==".json":
                json.loads(buf)
            else:
                buf.decode("utf-8-sig")
            digest=hashlib.sha256(buf).digest()
            if digest in seen:
                raise ValueError("内容重复："+seen[digest])
            if result["directory"] is None:
                folder.mkdir()
                result["directory"]=folder.name
            dest=folder/n
            if folder.is_symlink() or folder.is_junction():
                raise ValueError("目标路径已改变")
            with dest.open("xb") as output:
                output.write(buf)
            if os.name=="nt" and not local:
                try:
                    with open(str(dest)+":Zone.Identifier","x",encoding="ascii") as zone:
                        zone.write("[ZoneTransfer]\nZoneId=3\n")
                except OSError:
                    details["warning"]="文件系统不支持标记网络来源"
            if hashlib.sha256(dest.read_bytes()).digest()!=digest:
                raise ValueError("写入后校验失败")
            seen[digest]=n
            result["saved"].append(details)
        except Exception as error:
            result["failed"].append({"name":n,"reason":failure(error)})
        if progress:
            progress(len(result["saved"]),len(result["failed"]),len(files))
    return result

def report(saved, failed, total):
    print(json.dumps({"savedCount":saved,"failedCount":failed,"total":total}),flush=True)

if __name__=="__main__":
    try:
        result=download(json.loads(sys.stdin.buffer.read()),desktop(),report)
    except Exception as error:
        result={"error":failure(error)}
    print(json.dumps(result),flush=True)


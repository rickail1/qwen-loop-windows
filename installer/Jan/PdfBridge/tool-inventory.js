(() => {
  if (window.top !== window || location.origin !== "http://tauri.localhost") return;
  const endpoint = "__JAN_INVENTORY_ENDPOINT__";
  const key = "__JAN_INVENTORY_KEY__";
  const mcpPath = "/settings/mcp-servers";
  const fragment = "#jan-local-tools";
  const pane = document.createElement("section");
  pane.id = "jan-local-tools-page";
  pane.className = "bg-card text-card-foreground rounded-lg w-full";
  pane.style.cssText = "box-sizing:border-box;min-width:0;padding:16px;overflow-wrap:anywhere";
  pane.setAttribute("aria-labelledby","jan-local-tools-title");
  const heading = document.createElement("h1");
  heading.id = "jan-local-tools-title";
  heading.className = "text-foreground font-medium text-base font-studio mb-4";
  heading.textContent = "本地工具";
  const filter = document.createElement("input");
  filter.type = "search";
  filter.placeholder = "搜索名称、用途或版本";
  filter.setAttribute("aria-label",filter.placeholder);
  filter.className = "bg-transparent border border-border text-foreground px-3 py-2 rounded-lg text-sm w-full mb-3";
  const warning = document.createElement("p");
  warning.className = "text-sm text-muted-foreground mb-3";
  warning.hidden = true;
  const rows = document.createElement("div");
  rows.className = "divide-y divide-border";
  const feedback = element("p","text-sm text-muted-foreground","");
  feedback.setAttribute("role","status");
  pane.append(heading,warning,filter,feedback,rows);
  let installed = [];
  const expanded = new Set();
  const pending = new Set();
  let host;
  let headerAction;
  let loaded;
  let polling = false;
  let revision = 0;

  function element(tag, classes, value) {
    const node = document.createElement(tag);
    node.className = classes;
    node.textContent = value;
    return node;
  }

  const actionStyle = "text-sm rounded-full px-3 py-1.5 bg-secondary hover:opacity-80";

  function action(label, handler) {
    const button = element("button",actionStyle,label);
    button.type = "button";
    button.onclick = handler;
    return button;
  }

  async function request(suffix,options = {}) {
    const response = await fetch(endpoint+"/qwen/tools"+suffix,{
      signal:AbortSignal.timeout(4000),...options,headers:{"X-Jan-Pdf-Key":key,...options.headers},cache:"no-store",
    });
    const packet = await response.json();
    if (!response.ok) throw new Error(packet.error || "读取本地工具清单失败。");
    return packet;
  }

  async function change(tool,command) {
    if (pending.size) return;
    revision++;
    pending.add(tool.id);
    feedback.textContent = "";
    draw();
    try {
      const packet = await request("/action",{
        method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({id:tool.id,action:command.id}),
        signal:AbortSignal.timeout(16000),
      });
      installed = packet.items;
      feedback.textContent = packet.message;
    } catch (error) {
      feedback.textContent = error.message;
    } finally {
      pending.delete(tool.id);
      draw();
      [...pane.querySelectorAll("[data-jan-tool-action]")].find(button=>
        button.dataset.janToolAction === tool.id+":"+command.id)?.focus();
    }
  }

  function statuses(tool) {
    const container = element("div","flex flex-wrap items-center justify-end gap-2 text-sm","");
    const state = tool.blockedBy ? `随 ${tool.blockedBy} 禁用` :
      typeof tool.enabled === "boolean" ? tool.enabled ? "已启用" : "已禁用" : "";
    if (state) container.append(element("span","text-muted-foreground",state));
    if (tool.runtime) {
      const status = element("span","inline-flex items-center gap-1.5 text-muted-foreground","");
      const dot = element("span","","");
      dot.style.cssText = "width:7px;height:7px;border-radius:50%;background:" +
        (["处理中","运行中","已加载"].includes(tool.runtime) ? "#24a269" : "#8c939e");
      dot.setAttribute("aria-hidden","true");
      status.append(dot,element("span","",tool.runtime));
      status.title = "运行状态";
      status.dataset.janToolRuntime = tool.id;
      container.append(status);
    }
    for (const command of tool.actions) {
      const button = action(pending.has(tool.id) ? "正在处理…" : command.label,()=>change(tool,command));
      button.dataset.janToolAction = tool.id+":"+command.id;
      if (command.id === "toggle") button.dataset.janToolToggle = tool.id;
      button.disabled = pending.size > 0 || command.disabled;
      if (command.disabled && tool.blockedBy) button.title = "请先启用 " + tool.blockedBy;
      container.append(button);
    }
    return container;
  }

  function draw() {
    const query = filter.value.trim().toLocaleLowerCase();
    rows.replaceChildren();
    for (const tool of installed) {
      if (![tool.name,tool.kind,tool.version,tool.description].join(" ").toLocaleLowerCase().includes(query)) continue;
      const row = element("article","py-3","");
      const overview = element("div","flex flex-wrap gap-3 items-start justify-between","");
      const info = element("div","min-w-0 space-y-1","");
      info.style.flex = "1 1 200px";
      info.append(
        element("h2","font-medium text-sm",tool.name),
        element("p","text-xs text-muted-foreground",`${tool.kind} · ${tool.version}`),
        element("p","text-sm",tool.description),
      );
      const detail = element("details","mt-2","");
      detail.open = expanded.has(tool.id);
      detail.ontoggle = ()=>{ if (detail.open) expanded.add(tool.id); else expanded.delete(tool.id); };
      const summary = element("summary","cursor-pointer w-fit text-sm text-muted-foreground hover:text-foreground","详情");
      const actions = element("div","flex flex-wrap items-center gap-2 mt-2","");
      if (tool.url) {
        const site = element("a",actionStyle,"官网 ↗");
        site.href = tool.url;
        site.target = "_blank";
        site.rel = "noopener noreferrer";
        actions.append(site);
      }
      detail.append(summary);
      if (tool.directory) {
        detail.append(element("code","block text-xs text-muted-foreground break-all mt-2",tool.directory));
        actions.append(action("打开目录",async()=>{
          try {
            await window.__TAURI_INTERNALS__.invoke("plugin:opener|open_path",{path:tool.directory});
          } catch {
            feedback.textContent = "无法打开目录，可以从详情复制路径。";
          }
        }));
      }
      if (tool.settingsPath) {
        const settings = element("a",actionStyle,"打开设置");
        settings.href = tool.settingsPath;
        actions.append(settings);
      }
      detail.append(actions);
      overview.append(info,statuses(tool));
      row.append(overview,detail);
      rows.append(row);
    }
    if (!rows.childElementCount) rows.append(element("p","text-sm text-muted-foreground py-4","没有匹配的工具"));
  }

  async function load(initial = false) {
    if (!host || polling || pending.size || document.hidden) return;
    polling = true;
    const priorHost = host;
    const requestRevision = revision;
    if (initial) rows.textContent = "正在读取本机安装信息…";
    try {
      const packet = await request("");
      if (host !== priorHost || revision !== requestRevision) return;
      const changed = JSON.stringify(installed) !== JSON.stringify(packet.items);
      installed = packet.items;
      warning.hidden = packet.uiCompatible !== false;
      warning.textContent = "当前 Jan 程序和已验收版本不一致。附件与 Qwen 界面定制需要重新验收。";
      if (initial || changed || !rows.firstElementChild) draw();
    } catch {
      if (!installed.length) rows.textContent = "读取本地工具清单失败，稍后会重试。";
    } finally {
      polling = false;
    }
  }

  const nav = document.createElement("a");
  nav.id = "jan-local-tools-entry";
  nav.href = mcpPath+fragment;
  const svgNS = "http://www.w3.org/2000/svg";
  const icon = document.createElementNS(svgNS,"svg");
  for (const [key,value] of Object.entries({width:"18",height:"18",viewBox:"0 0 24 24",
    fill:"none",stroke:"currentColor","stroke-width":"2","stroke-linecap":"round",
    "stroke-linejoin":"round","aria-hidden":"true",class:"shrink-0 text-muted-foreground"})) {
    icon.setAttribute(key,value);
  }
  const caseOutline = document.createElementNS(svgNS,"path");
  caseOutline.setAttribute("d","M4 8h16a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1z M8 8V5a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v3 M3 13h18 M8 12v2m8-2v2");
  icon.append(caseOutline);
  nav.append(icon,element("span","","本地工具"));
  filter.oninput = draw;

  function mount() {
    const mcp = document.querySelector(`a[href="${mcpPath}"]`);
    if (!mcp) return;
    if (mcp.nextElementSibling !== nav) mcp.after(nav);
    const active = location.pathname === mcpPath && location.hash === fragment;
    const baseClasses = mcp.className.replace(/(?:^|\s)active(?=\s|$)/g,"");
    const wanted = baseClasses + (active ? " active" : "");
    if (nav.className !== wanted) nav.className = wanted;
    if (active) nav.setAttribute("aria-current","page");
    else nav.removeAttribute("aria-current");
    const sidebar = mcp.closest(".w-58");
    const content = sidebar?.nextElementSibling;
    if (!active || !content?.classList.contains("overflow-y-auto")) {
      if (host) host.removeAttribute("data-jan-local-tools-active");
      headerAction?.removeAttribute("data-jan-hidden-mcp-action");
      headerAction = undefined;
      if (pane.isConnected) pane.remove();
      host = undefined;
      loaded = false;
      return;
    }
    if (host !== content) {
      if (host) host.removeAttribute("data-jan-local-tools-active");
      headerAction?.removeAttribute("data-jan-hidden-mcp-action");
      host = content;
      host.setAttribute("data-jan-local-tools-active","");
      host.append(pane);
      headerAction = host.parentElement.previousElementSibling?.querySelector("button:has(svg.tabler-icon-plus)");
      headerAction?.setAttribute("data-jan-hidden-mcp-action","");
    }
    if (!loaded) {
      loaded = true;
      void load(true);
    }
  }

  function init() {
    const style = document.createElement("style");
    style.textContent =
      '[data-jan-local-tools-active] > :not(#jan-local-tools-page){display:none!important}' +
      '[data-jan-hidden-mcp-action]{display:none!important}' +
      ':has([data-jan-local-tools-active]) a[href="/settings/mcp-servers"]:not(:hover){background:transparent!important}';
    document.head.append(style);
    new MutationObserver(mount).observe(document.documentElement,{subtree:true,childList:true});
    addEventListener("hashchange",mount);
    addEventListener("popstate",mount);
    document.addEventListener("visibilitychange",()=>void load());
    setInterval(()=>void load(),1500);
    mount();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded",init,{once:true});
  else init();
})();

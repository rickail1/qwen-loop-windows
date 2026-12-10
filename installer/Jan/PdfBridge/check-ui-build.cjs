"use strict";
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const expected = require("./jan-ui-build.json");

async function sha256(file) {
  const hash = crypto.createHash("sha256");
  for await (const chunk of fs.createReadStream(file)) hash.update(chunk);
  return hash.digest("hex");
}

async function checkUiBuild(exe = path.resolve(__dirname,"../App/Jan-Desktop.exe"),
                            assets = path.join(__dirname,"assets")) {
  const files = [[exe,expected.executableSha256],...Object.entries(expected.assets)
    .map(([name,digest])=>[path.join(assets,name),digest])];
  const checked = await Promise.all(files.map(async ([file,expectedDigest])=>{
    try {
      const actual = await sha256(file);
      return {file,match:actual===expectedDigest,actual};
    } catch (error) {
      return {file,match:false,error:error.code || error.message};
    }
  }));
  return {compatible:checked.every(item=>item.match),testedVersion:expected.version,checked};
}

if (require.main === module) {
  checkUiBuild(process.argv[2]).then(result=>{
    console.log(JSON.stringify(result,null,2));
    process.exitCode = result.compatible ? 0 : 2;
  }).catch(error=>{
    console.error(error.message);
    process.exitCode = 1;
  });
}
module.exports = {checkUiBuild};

"use strict";

const provider = "qwen-local";
const tier = require("node:fs").readFileSync(require("node:path").join(__dirname, "../../setup/model-tier.txt"), "utf8").trim().toLowerCase();
if (!["compact", "balanced", "ultra"].includes(tier)) throw Error("Invalid SC117 model selection");
const model = "qwen4-35b-a3b-" + tier;
const endpoint = "http://127.0.0.1:8091/jan/v1";
const factory = "model-factory-DVE0FmWy.js";
const transport = "custom-chat-transport-e_Q5_FQk.js";
const picker = "DropdownModelProvider-BLNp8Lyp.js";
const assets = new Set([factory,transport,picker]);
const quote = JSON.stringify;

function patchProvider(source,filename,replaceOne) {
  if (filename === factory) {
    // Keep Responses (image, reasoning and multi-turn replay) only for this
    // exact local endpoint. Other custom providers use Jan's normal dispatch.
    const native = 'case"openai":return this.createOpenAIModel(n,a,i);';
    return replaceOne(source,native,native+
      `case${quote(provider)}:if(n===${quote(model)}&&a.base_url===${quote(endpoint)})return this.createOpenAIModel(n,{...a,api_key:a.api_key||"local-qwen"},i);return this.createOpenAICompatibleModel(n,a,i);`);
  }
  if (filename === transport) {
    return replaceOne(source,'if(e==="openai"){const r=o?Na[o]',
      `if(e==="openai"||(e===${quote(provider)}&&t?.id===${quote(model)})){const r=o?Na[o]`);
  }
  if (filename === picker) {
    const trigger = '"data-testid":"model-selector-trigger",';
    source = replaceOne(source,trigger,trigger+
      `"data-jan-managed-qwen":c===${quote(provider)}&&u?.id===${quote(model)}&&se?.base_url===${quote(endpoint)}?"true":void 0,`);
    source = replaceOne(source,'he==="anthropic"||he==="openai")&&',
      `he==="anthropic"||he==="openai"||(he===${quote(provider)}&&I?.id===${quote(model)}))&&`);
    return replaceOne(source,'if(he==="openai"){const ue=',
      `if(he==="openai"||(he===${quote(provider)}&&I?.id===${quote(model)})){const ue=`);
  }
  return source;
}

module.exports = {assets,patchProvider};

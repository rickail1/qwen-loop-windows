"use strict";

const provider = "qwen-local";
const fs = require("node:fs");
const path = require("node:path");
const setup = path.join(__dirname, "../../setup");
const tier = fs.readFileSync(path.join(setup, "model-tier.txt"), "utf8").trim();
const {tiers} = JSON.parse(fs.readFileSync(path.join(setup, "downloads.json"), "utf8").replace(/^\uFEFF/, ""));
if (!Object.hasOwn(tiers, tier)) throw Error("Unknown model selection");
const model = "qwen4-35b-a3b-" + tier.toLowerCase();
const endpoint = "http://127.0.0.1:8091/jan/v1";
const factory = "model-factory-DVE0FmWy.js";
const transport = "custom-chat-transport-e_Q5_FQk.js";
const picker = "DropdownModelProvider-BLNp8Lyp.js";
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
const avatar = "ProvidersAvatar-BwEQmga7.js";
const assets = new Set([factory,transport,picker,avatar]);
const quote = JSON.stringify;
const exaPolicy = [
  "Exa has a limited allowance. For a quick news check, make one focused web_search call and compare up to three distinct, relevant sources from its results.",
  "Answer from those results when the snippets are sufficient. Only if a key fact is missing, fetch one relevant page. Do not repeat searches or fetch every result merely to increase the source count.",
  "If Exa reports a rate limit, stop calling Exa for this turn and say which facts could not be verified. For broader research or additional lookups, use Cloak if the user has enabled it and the request permits it.",
].join(" ");

function patchProvider(source,filename,replaceOne) {
  if (filename === avatar) {
    const logo = "data:image/png;base64,"+readFileSync(join(__dirname,"assets/qwen-local.png")).toString("base64");
    source = replaceOne(source,"s(e.provider)===void 0?","e.provider!==" + quote(provider) + "&&s(e.provider)===void 0?");
    return replaceOne(source,"src:s(e.provider),","src:e.provider===" + quote(provider) + "?" + quote(logo) + ":s(e.provider),");
  }
  if (filename === factory) {
    // Keep Responses (image, reasoning and multi-turn replay) only for this
    // exact local endpoint. Other custom providers use Jan's normal dispatch.
    const native = 'case"openai":return this.createOpenAIModel(n,a,i);';
    return replaceOne(source,native,native+
      `case${quote(provider)}:if(n===${quote(model)}&&a.base_url===${quote(endpoint)})return this.createOpenAIModel(n,{...a,api_key:a.api_key||"local-qwen"},i);return this.createOpenAICompatibleModel(n,a,i);`);
  }
  if (filename === transport) {
    const marker='this.lastUserMessage=ai(t.messages);';
    source=replaceOne(source,marker,marker+
      `if(a===${quote(provider)}&&i===${quote(model)}&&u.base_url===${quote(endpoint)}&&window.__omniChat){
        const stream=await window.__omniChat(t,()=>{if(O.getState().currentStreamThreadId===s)O.getState().setCurrentStreamThreadId(void 0)});
        if(stream)return stream;
      }`);
    source = replaceOne(source,'if(e==="openai"){const r=o?Na[o]',
      `if(e==="openai"||(e===${quote(provider)}&&t?.id===${quote(model)})){const r=o?Na[o]`);
    source = replaceOne(source,'m=await fa(u,f,i,a,l);',
      'm=await fa(u,a==="exa"?Math.min(3,Math.max(1,Number.isFinite(f)?Math.floor(f):3)):f,i,a,l);');
    source = replaceOne(source,'"Cite each distinct source you rely on; do not add a separate references","or sources section."].join(" "):""}',
      `"Cite each distinct source you rely on; do not add a separate references","or sources section.",...(Me.getState().searchProvider==="exa"?[${quote(exaPolicy)}]:[])].join(" "):""}`);
    return replaceOne(source,'catch(u){return{error:u&&typeof u=="object"&&"message"in u?String(u.message):String(u)}}}function ja(e,t)',
      'catch(u){const message=u&&typeof u=="object"&&"message"in u?String(u.message):String(u);return{error:a==="exa"&&/(rate limit|\\b429\\b|quota)/i.test(message)?"Exa rate limit reached. Do not retry Exa for this turn. Answer from available sources or use Cloak if appropriate.":message}}}function ja(e,t)');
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

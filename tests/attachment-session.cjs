"use strict";
const assert=require("node:assert/strict");
const session=require(process.cwd()+"/Jan/PdfBridge/attachment-session.cjs");
const image=s=>({type:"file",mediaType:"image/png",url:"data:image/png;base64,"+s});
const first={role:"user",parts:[image("YQ=="),image("Yg==")]};
const next={role:"user",parts:[{type:"text",text:"继续"}]};
const build=(...messages)=>session({messages},x=>x,{dialog:()=>({open:async()=>null})});
const calls=[];
const asset="a".repeat(32)+".jpg";
global.fetch=async(url,o)=>{
  assert.equal(url,"http://127.0.0.1:8091/jan/attachment");
  calls.push(JSON.parse(o.body));
  return {ok:true,json:async()=>({asset})};
};
const options={toolCallId:"one"};
async function links(s){
  const stream=new ReadableStream({start(c){c.enqueue({type:"text-end",id:"e"});c.close();}});
  const chunks=[];
  for await(const chunk of s.deliver(stream))if(chunk.delta)chunks.push(chunk.delta);
  return chunks;
}
(async()=>{
  const a=build(first,next),b=build({role:"user",parts:[image("Yw==")]});
  await a.tools.jan_manga_batch.execute({source:"images",directory:"ignored"},options);
  assert.deepEqual(calls.pop(),{tool:"manga",images:first.parts.map(f=>f.url)});
  assert.ok((await b.tools.jan_image_yoloe.execute({image:2},options)).error);
  assert.equal(calls.length,0);
  await b.tools.jan_image_yoloe.execute({image:1},options);
  assert.equal(calls.pop().image,image("Yw==").url);
  assert.equal((await links(b)).length,1);
  const reply={role:"assistant",parts:[{type:"tool-jan_image_yoloe",toolCallId:"one",output:{asset}}]};
  assert.equal((await links(build(first,reply))).length,1);
  assert.equal((await links(build(first,reply,next))).length,0);
  assert.ok((await build(next).tools.jan_manga_batch.execute({source:"folder"},options)).cancelled);
  assert.equal(calls.length,0);
  const chosen=session({messages:[next]},x=>x,{dialog:()=>({open:async options=>{
    assert.equal(options.directory,true);
    return ["chosen"];
  }})});
  await chosen.tools.jan_manga_batch.execute({source:"folder",directory:"model supplied"},options);
  assert.deepEqual(calls.pop(),{tool:"manga",directory:"chosen"});
  // Jan executes only after approval. Neither JSON nor a matching tool ID
  // can carry the handler across threads.
  const {clientTools}=require(process.cwd()+"/Jan/PdfBridge/qwen-provider.cjs");
  const symbol=Symbol.for("jan.qwen.execute");
  const name="jan_manga_batch";
  const local=clientTools({},a.tools);
  assert.equal(local.tools[name].execute,undefined);
  const event={type:"tool-input-available",toolName:name,toolCallId:"same"};
  async function bind(client,chunk){
    const stream=new ReadableStream({start(c){c.enqueue(chunk);c.close();}});
    return (await client.bind(stream).getReader().read()).value;
  }
  const bound=await bind(local,event);
  assert.deepEqual(JSON.parse(JSON.stringify(bound)),event);
  assert.equal(event[symbol],undefined);
  assert.equal(bound[symbol],a.tools[name].execute);
  assert.equal((await bind(clientTools({},b.tools),event))[symbol],b.tools[name].execute);
  assert.equal((await bind(local,{...event,providerExecuted:true}))[symbol],undefined);
  assert.equal((await bind(local,{...event,type:"tool-input-error"}))[symbol],undefined);
  const native={execute:()=>null};
  const conflict=clientTools({[name]:native},a.tools);
  assert.equal(conflict.tools[name],native);
  assert.equal((await bind(conflict,event))[symbol],undefined);
  assert.equal(calls.length,0);
  const prior={role:"assistant",parts:[{...reply.parts[0],input:{image:1}}]};
  const replay=build(first,prior).tools.jan_image_yoloe;
  assert.equal((await replay.execute({image:1},options)).asset,asset);
  assert.equal(calls.length,0);
  await replay.execute({image:2},options);
  await replay.execute({image:2},options);
  assert.equal(calls.length,1);
  calls.pop();
  await build(first,prior,next).tools.jan_image_yoloe.execute({image:1},options);
  assert.equal(calls.length,1);
  calls.pop();
  const result=(source,total)=>({role:"assistant",parts:[
    {type:"tool-jan_manga_batch",input:{source},output:{total}}]});
  const third={role:"user",parts:[image("Yw==")]};
  const fourth={role:"user",parts:[image("ZA==")]};
  const previous=[first,result("images",2),third];
  const send=async(history,source)=>build(...history).tools.jan_manga_batch.execute({source},options);
  await send(previous,"append");
  assert.deepEqual(calls.pop().images,[...first.parts,...third.parts].map(p=>p.url));
  await send([...previous,result("append",3),fourth],"append");
  assert.equal(calls.pop().images.length,4);
  await send([...previous,result("append",3),next],"resume");
  assert.equal(calls.pop().images.length,3);
  assert.ok((await send([third],"append")).error);
  assert.ok((await send([first,result("folder",2),third],"append")).error);
  assert.ok((await send([first,result("images",3),third],"append")).error);
  const duplicate=build(first,result("images",2),first).tools.jan_manga_batch;
  assert.match(duplicate.description,/重复/);
  await duplicate.execute({source:"append"},options);
  assert.equal(calls.pop().images.length,4);
  assert.equal(calls.length,0);
  console.log("PASS attachment scope, continuation, replay, cancellation");
})();

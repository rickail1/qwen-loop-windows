"use strict";

window.StrataVisual = (() => {
  const photoMime = /^data:(image\/(?:jpeg|png|webp));base64,([A-Za-z0-9+/]+={0,2})$/;
  const routerPrompt = [
    "Route a local photo question. Return only a JSON object with keys:",
    'vision (boolean), ocr ("none","text","layout"), detection ("none","automatic","labels","reference"),',
    "labels (array of up to 8 short English singular object names), masks (boolean).",
    "Use vision for scene, chart or interface understanding, spatial questions, and general image description.",
    "Use ocr text for transcription, codes, and reading screenshots; ocr layout for page/table structure and cells.",
    "Pure transcription can use OCR alone. Combine OCR and vision when both contribute, e.g. diagnosing a screenshot.",
    "Use detection for explicitly locating, counting, marking or segmenting objects. A named target MUST set detection=labels and translate each named object into a short English label. Automatic MUST NOT be used when the requested classes are named.",
    'Examples: “给汽车和骑车人画框，分别数一下” -> {"vision":false,"ocr":"none","detection":"labels","labels":["car","cyclist"],"masks":false}.',
    '“标注画面中你认得的所有物体” -> {"vision":false,"ocr":"none","detection":"automatic","labels":[],"masks":false}.',
    '“第一张是参考图，在第二张找同类物体并标出轮廓” (two photos) -> {"vision":false,"ocr":"none","detection":"reference","labels":[],"masks":true}.',
    '“图标是什么颜色，下面编号是多少” -> {"vision":true,"ocr":"text","detection":"none","labels":[],"masks":false}.',
    "Output only the five fields. Do not copy the input question into the answer.",
    "Use automatic for detecting/marking objects with no named category.",
    "Use reference only if two photos are provided and the user explicitly asks to find an example from one in the other.",
    "For reference, treat the first image as the tightly cropped reference, the second as target. Set masks when asked for outlines or segmentation.",
    "Ordinary what-is-this and scene descriptions use vision alone. Never run all tools by default.",
  ].join(" ");

  const routeFormat = {type: "json_schema", json_schema: {name: "local_photo_route", strict: true, schema: {
    type: "object", additionalProperties: false,
    required: ["vision", "ocr", "detection", "labels", "masks"],
    properties: {
      vision: {type: "boolean"}, ocr: {enum: ["none", "text", "layout"]},
      detection: {enum: ["none", "automatic", "labels", "reference"]},
      labels: {type: "array", items: {type: "string"}, maxItems: 8},
      masks: {type: "boolean"},
    },
  }}};

  function fallback(question, imageCount) {
    const reference = imageCount >= 2 && /参考图|相似物体|同样的物体|reference image/i.test(question);
    const masks = /分割|轮廓|掩膜|segment|mask|outline/i.test(question);
    const detection = /计数|数一数|有几[只个辆张台根件]|定位|框出|圈出|标注|count|bounding box|detect/i.test(question) || masks;
    const ocr = /表格|行列|table cells/i.test(question) ? "layout"
      : /抄|文字|识字|写了什么|编号|报错|transcrib|text|error/i.test(question) || !question ? "text" : "none";
    return {vision: !detection && (ocr === "none" || !question || /报错|颜色|色块|画面|场景|color|scene|error/i.test(question)),
            ocr, detection: reference ? "reference" : detection ? "automatic" : "none", labels: [], masks};
  }

  async function route(question, count, model, headers) {
    if (!question) return fallback("", count);
    try {
      const response = await fetch("v1/chat/completions", {
        method: "POST", headers, signal: AbortSignal.timeout(12000),
        body: JSON.stringify({
          model, max_tokens: 180, temperature: 0, reasoning_effort: "none",
          response_format: routeFormat,
          messages: [{role: "system", content: routerPrompt},
            {role: "user", content: `Attached photo count: ${count}. User question:\n${question.slice(0, 1500)}`}],
        }),
      });
      if (!response.ok) throw Error("Router unavailable");
      const reply = await response.json();
      const parsed = JSON.parse(reply.choices[0].message.content);
      const plan = parsed.route || parsed;
      const labels = Array.isArray(plan.labels) ? plan.labels.filter(x => typeof x === "string" && x.trim().length > 0 && x.length <= 64).slice(0, 8) : [];
      const detection = plan.detection === "reference" && count < 2
        ? "none" : plan.detection === "labels" && !labels.length ? "automatic" : plan.detection;
      if (!["none", "text", "layout"].includes(plan.ocr) || !["none", "automatic", "labels", "reference"].includes(detection)) {
        throw Error("Invalid route");
      }
      if (plan.vision !== true && plan.ocr === "none" && detection === "none") throw Error("Empty route");
      return {vision: plan.vision === true, ocr: plan.ocr, detection, labels, masks: plan.masks === true};
    } catch {
      return fallback(question, count);
    }
  }

  async function extract(kind, body, type, headers) {
    const response = await fetch(`attachments/${kind}`, {
      method: "POST", headers: {...headers, "Content-Type": type,
        "X-Strata-Attachment": kind === "photo-text" ? "photo" : kind}, body,
      signal: AbortSignal.timeout(90000),
    });
    const result = await response.json();
    if (!response.ok || result.error) throw Error(result.error || `HTTP ${response.status}`);
    return result;
  }

  async function prepare(payload, model, headers, startStep) {
    const photos = payload.images.filter(image => photoMime.test(image.url || ""));
    if (!photos.length) return {labels: [], failed: []};
    const choosing = payload.text ? startStep("选择图片处理方式", "v1/chat/completions", {图片: photos.length}) : null;
    const plan = await route(payload.text, photos.length, model, {...headers, "Content-Type": "application/json"});
    choosing?.(true, "已确定本轮需要的图片处理步骤。");
    const reference = plan.detection === "reference" ? photos[0] : null;
    const actions = new Set();
    const failed = [];
    const resultFiles = [];
    const record = [];
    for (const image of photos) {
      image.sendVision = plan.vision;
      const item = {reference: image === reference};
      record.push(item);
      const [, type, encoded] = image.url.match(photoMime);
      if (plan.ocr !== "none" && image !== reference) {
        const layout = plan.ocr === "layout";
        item.ocr = {tool: layout ? "PP-StructureV3" : "PP-OCRv6 Medium", ok: false};
        const step = startStep("PaddleOCR " + item.ocr.tool,
          layout ? "attachments/photo-layout" : "attachments/photo-text", {图片: image.name});
        try {
          const source = await (await fetch(image.url)).blob();
          const result = await extract(layout ? "photo-layout" : "photo-text", source, type, headers);
          const limit = result.text_limit ? "\n[文字达到附件上限，仅提供部分正文]" : "";
          resultFiles.push({kind: "file", name: `${image.name} · 识别文字`, text: result.text + limit});
          item.ocr.ok = true;
          step(true, `已提取 ${result.text.length} 字符${result.text_limit ? "（已截断）" : ""}。`);
          actions.add(layout ? "版面 OCR" : "OCR");
        } catch (error) {
          step(false, error.message);
          failed.push(`OCR：${error.message}`);
          image.sendVision = true;
        }
      }
      if (plan.detection !== "none" && image !== reference) {
        item.detect = {mode: plan.detection, ok: false};
        const step = startStep("YOLOE-26s", "attachments/detect",
          {图片: image.name, 模式: plan.detection, 类别: plan.labels, 参考图: reference?.name, 分割轮廓: plan.masks});
        try {
          const result = await extract("detect", JSON.stringify({
            image: encoded, mode: plan.detection, labels: plan.labels, masks: plan.masks,
            reference: reference?.url.match(photoMime)[2],
          }), "application/json", headers);
          const objects = result.objects.map(object => ({
            ...object, label: reference && object.label === "object0" ? "与参考图匹配的物体" : object.label,
          }));
          const counts = reference && result.counts.object0 != null
            ? {"与参考图匹配的物体": result.counts.object0} : result.counts;
          image.annotation = `data:image/jpeg;base64,${result.jpeg}`;
          resultFiles.push({kind: "file", name: `${image.name} · YOLOE 检测结果`,
            text: "本地检测结果。box 是归一化 [左, 上, 右, 下]，未检测到不能证明不存在。\n" +
              JSON.stringify({counts, objects, capped: result.capped})});
          item.detect.ok = true;
          step(true, objects.length ? `检测结果：${Object.entries(counts).map(([name, n]) => `${name} × ${n}`).join("，")}` : "未检出目标。");
          actions.add("YOLOE");
        } catch (error) {
          step(false, error.message);
          failed.push(`YOLOE：${error.message}`);
          image.sendVision = true;
        }
      }
      item.vision = image.sendVision;
      if (item.vision) actions.add("原图理解");
    }
    payload.files.push(...resultFiles);
    return {labels: [...actions], failed, record};
  }

  return {prepare, canAnalyze: image => photoMime.test(image.url || "")};
})();


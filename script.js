const bootIcons = () => {
  if (window.lucide) {
    window.lucide.createIcons();
  }
};

const topics = document.querySelectorAll(".topic");
const consultInput = document.querySelector("#consultInput");
const apiUrl = (path) => {
  if (window.location.protocol === "file:") {
    throw new Error("请通过本地服务或官网打开本页后提交预约。");
  }
  return path;
};

const submitLead = async (lead) => {
  const response = await fetch(apiUrl("/api/leads"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(lead),
  });
  if (!response.ok) throw new Error("提交失败");
  return response.json();
};

const submitSmileReport = async ({ phone, interest, image, mask, previewMode }) => {
  const response = await fetch(apiUrl("/api/smile-report"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ phone, interest, image, mask, previewMode }),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.message || "提交失败");
    error.data = data;
    throw error;
  }
  return data;
};

const escapeHtml = (value) => String(value ?? "")
  .replace(/&/g, "&amp;")
  .replace(/</g, "&lt;")
  .replace(/>/g, "&gt;")
  .replace(/"/g, "&quot;")
  .replace(/'/g, "&#39;");

topics.forEach((topic) => {
  topic.addEventListener("click", () => {
    topics.forEach((item) => item.classList.remove("is-active"));
    topic.classList.add("is-active");
    if (consultInput) {
      consultInput.value = `我想了解${topic.dataset.topic}`;
      consultInput.focus();
    }
  });
});

const consultForm = document.querySelector(".consult-form");
if (consultForm && consultInput) {
  consultForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const message = consultInput.value.trim() || "我想预约口腔检查";
    consultInput.value = message;
    const button = consultForm.querySelector("button[type='submit'] span");
    if (button) button.textContent = "已提交";
    try {
      await submitLead({
        name: "官网访客",
        phone: "",
        interest: message,
        source: "官网快捷咨询",
      });
    } catch {
      if (button) button.textContent = "咨询";
    }
  });
}

const smileCanvas = document.querySelector("#smileCanvas");
const smileUpload = document.querySelector("#smileUpload");
const smileDemo = document.querySelector("#smileDemo");
const smileEmpty = document.querySelector("#smileEmpty");
const smileStatus = document.querySelector("#smileStatus");
let selectedSmileImage = "";
let selectedTeethPatchImage = "";
let selectedTeethMaskImage = "";
let selectedTeethPatchBox = null;
let generatedSmileImage = "";

const dentalFindings = {
  photo_limited: {
    title: "照片信息有限",
    category: "资料质量",
    severity: "low",
    lead: "补拍标准口内照/基础检查",
    explain: "当前照片可能无法完整观察牙面、牙龈和咬合关系，只适合做初步方向判断。",
    check: "建议补充正面咬合、上牙、下牙、左右侧咬合照片，并到店做口腔基础检查。",
  },
  caries: {
    title: "疑似龋齿或黑点风险",
    category: "龋齿",
    severity: "medium",
    lead: "龋齿补牙评估",
    explain: "牙面黑点、龋洞或牙体缺损可能提示龋齿风险，早期处理通常更简单。",
    check: "建议医生结合探诊和必要的 X 光片判断是否需要充填、根管或儿童预成冠修复。",
  },
  child_prevention: {
    title: "儿童防龋管理需求",
    category: "儿童口腔",
    severity: "medium",
    lead: "儿童涂氟/窝沟封闭评估",
    explain: "儿童乳磨牙和新萌出的恒磨牙窝沟较深，清洁难度高，是龋齿高发区域。",
    check: "建议儿童口腔科评估是否适合涂氟、窝沟封闭，以及是否已有乳牙龋坏需要处理。",
  },
  gum: {
    title: "牙龈/牙周可见风险",
    category: "牙周",
    severity: "high",
    lead: "牙周洁治评估",
    explain: "牙龈红肿、刷牙出血和牙结石常与菌斑控制不足有关，照片无法判断牙周袋深度。",
    check: "建议做牙周基础检查和洁治评估，必要时由医生判断是否需要龈下刮治、根面平整等治疗。",
  },
  malocclusion: {
    title: "牙列拥挤/咬合异常线索",
    category: "正畸",
    severity: "medium",
    lead: "正畸面诊评估",
    explain: "牙列不齐可能增加清洁难度，也可能影响咬合受力、牙周健康和微笑美观。",
    check: "建议正畸面诊，结合口内检查、口扫和影像资料判断是否适合矫正。",
  },
  early_ortho: {
    title: "儿童早矫信号",
    category: "早矫",
    severity: "high",
    lead: "儿童早矫筛查",
    explain: "3-12 岁是观察颌骨、牙齿替换和口腔肌功能的重要阶段，反颌、乳牙滞留和口呼吸等问题需要尽早评估。",
    check: "建议儿童早矫评估，必要时结合拍片判断恒牙发育、间隙是否足够，以及是否需要间隙保持或肌功能干预。",
  },
  missing_teeth: {
    title: "缺牙/修复需求线索",
    category: "修复",
    severity: "high",
    lead: "缺牙种植/义齿评估",
    explain: "缺牙后邻牙可能倾斜，对颌牙可能伸长，也会影响咀嚼效率。",
    check: "建议做缺牙修复评估。种植方案需结合 CBCT 判断骨量；全口缺牙可评估活动牙或吸附性义齿。",
  },
  urgent: {
    title: "建议尽快就诊的信号",
    category: "急症",
    severity: "urgent",
    lead: "急症优先到院",
    explain: "明显肿胀、脓包、持续疼痛、外伤或出血不止不能只依赖线上初筛。",
    check: "建议尽快到院由医生面诊处理，必要时进行影像检查和应急治疗。",
  },
};

const dentalState = {
  view: "customer",
  photoCount: 0,
};

const dentalDisclaimer = "本报告基于口内照片进行健康风险初筛，不能替代医生面诊、探诊、牙周检查、X 光片或 CBCT 等专业检查；具体诊断和治疗方案需以医生现场评估为准。";

const setSmileStatus = (message) => {
  if (smileStatus) smileStatus.textContent = message;
};

const updatePhotoLimitedFinding = (isLimited) => {
  const checkbox = document.querySelector("#dentalFindingGrid input[value='photo_limited']");
  if (checkbox) checkbox.checked = isLimited;
};

const getDentalInput = () => {
  const checked = Array.from(document.querySelectorAll("#dentalFindingGrid input:checked"))
    .map((input) => dentalFindings[input.value])
    .filter(Boolean);
  return {
    name: document.querySelector("#dentalClientName")?.value.trim() || "顾客",
    ageGroup: document.querySelector("#dentalAgeGroup")?.value || "adult",
    concern: document.querySelector("#dentalConcern")?.value.trim() || "想了解牙齿健康情况",
    findings: checked,
    photoCount: dentalState.photoCount,
  };
};

const dentalAgeLabel = (ageGroup) => ({
  child: "儿童/青少年",
  adult: "成人",
  senior: "中老年",
}[ageGroup] || "成人");

const dentalSeverityRank = (severity) => ({
  low: 1,
  medium: 2,
  high: 3,
  urgent: 4,
}[severity] || 0);

const buildDentalReport = () => {
  const input = getDentalInput();
  const sorted = [...input.findings].sort((a, b) => dentalSeverityRank(b.severity) - dentalSeverityRank(a.severity));
  const scorePenalty = sorted.reduce((total, finding) => {
    const weight = { low: 6, medium: 13, high: 21, urgent: 32 }[finding.severity] || 0;
    return total + weight;
  }, 0);
  const score = Math.max(30, Math.min(96, 96 - scorePenalty - (input.photoCount > 0 && input.photoCount < 5 ? 8 : 0)));
  const hasUrgent = sorted.some((finding) => finding.severity === "urgent");
  const hasHigh = sorted.some((finding) => finding.severity === "high");
  const hasMedium = sorted.some((finding) => finding.severity === "medium");
  const risk = hasUrgent
    ? { label: "建议尽快就诊", className: "is-urgent" }
    : hasHigh || score < 58
      ? { label: "高风险", className: "is-high" }
      : hasMedium || score < 78
        ? { label: "中风险", className: "is-medium" }
        : { label: "低风险", className: "is-low" };
  const leads = [...new Set(sorted.map((finding) => finding.lead))];
  const primary = sorted.find((finding) => finding.severity !== "low") || sorted[0];
  const cta = primary
    ? `建议预约${primary.lead}，由医生结合现场检查确认。`
    : "建议预约一次口腔基础检查，由医生结合现场检查给出更准确的健康建议。";

  return {
    ...input,
    findings: sorted,
    score,
    risk,
    leads,
    cta,
  };
};

const renderDentalTags = (items) => items.map((item) => `<span>${escapeHtml(item)}</span>`).join("");

const renderDentalReport = () => {
  const output = document.querySelector("#dentalReportOutput");
  const badge = document.querySelector("#dentalRiskBadge");
  if (!output || !badge) return;

  const report = buildDentalReport();
  badge.textContent = report.risk.label;
  badge.className = report.risk.className;

  if (dentalState.view === "store") {
    output.innerHTML = `
      <div class="dental-report-summary">
        <div class="dental-score"><strong>${report.score}</strong><span>${report.risk.label}</span></div>
        <div class="dental-summary-copy">
          <strong>门店线索标签</strong>
          <div class="dental-report-tags">${renderDentalTags(report.leads.length ? report.leads : ["口腔基础检查"])}</div>
          <p>跟进逻辑：先共情客户主诉，再说明照片只能初筛，最后邀约到店确认。</p>
        </div>
      </div>
      <div class="dental-report-block">
        <strong>推荐话术</strong>
        <p>我理解您会担心${escapeHtml(report.concern)}。照片可以先帮我们判断方向，但龋齿、牙周和咬合问题都需要医生现场检查确认。${escapeHtml(report.cta)}</p>
      </div>
      <div class="dental-report-block">
        <strong>跟进重点</strong>
        <ul>${report.findings.map((finding) => `<li>${escapeHtml(finding.category)}：${escapeHtml(finding.check)}</li>`).join("")}</ul>
      </div>
      <div class="dental-report-disclaimer">${dentalDisclaimer}</div>
    `;
    return;
  }

  if (dentalState.view === "doctor") {
    output.innerHTML = `
      <div class="dental-report-summary">
        <div class="dental-score"><strong>${report.score}</strong><span>${report.risk.label}</span></div>
        <div class="dental-summary-copy">
          <strong>${escapeHtml(report.name)} · ${dentalAgeLabel(report.ageGroup)}</strong>
          <p>主诉：${escapeHtml(report.concern)}；照片数量：${report.photoCount} 张。</p>
        </div>
      </div>
      <div class="dental-report-block">
        <strong>结构化可见项</strong>
        <ul>${report.findings.map((finding) => `<li>${escapeHtml(finding.title)}：${escapeHtml(finding.check)}</li>`).join("")}</ul>
      </div>
      <div class="dental-report-block">
        <strong>复核边界</strong>
        <p>照片不用于确认骨量、牙槽骨吸收程度、牙髓状态、根尖炎或种植可行性；正畸、早矫、种植和复杂修复需结合面诊、口扫、影像和咬合评估。</p>
      </div>
      <div class="dental-report-disclaimer">${dentalDisclaimer}</div>
    `;
    return;
  }

  const visibleFindings = report.findings.length
    ? report.findings
    : [{
      title: "暂未记录明显风险",
      explain: "当前未勾选明显可见异常，但照片初筛不能替代医生检查。",
      check: "建议保持定期口腔检查，必要时补充标准口内照。",
    }];

  output.innerHTML = `
    <div class="dental-report-summary">
      <div class="dental-score"><strong>${report.score}</strong><span>参考分</span></div>
      <div class="dental-summary-copy">
        <strong>${escapeHtml(report.name)}，本次初筛为${report.risk.label}</strong>
        <p>根据照片和主诉，报告用于发现可见风险并安排下一步检查。</p>
        <div class="dental-report-tags">${renderDentalTags(report.leads.length ? report.leads : ["口腔基础检查"])}</div>
      </div>
    </div>
    ${visibleFindings.slice(0, 4).map((finding) => `
      <div class="dental-report-block">
        <strong>${escapeHtml(finding.title)}</strong>
        <p>${escapeHtml(finding.explain)}</p>
        <p>${escapeHtml(finding.check)}</p>
      </div>
    `).join("")}
    <div class="dental-report-block is-cta">
      <strong>建议下一步</strong>
      <p>${escapeHtml(report.cta)}</p>
    </div>
    <div class="dental-report-disclaimer">${dentalDisclaimer}</div>
  `;
};

const initDentalReportHook = () => {
  if (!document.querySelector("#dentalReportOutput")) return;
  document.querySelectorAll("#dentalFindingGrid input, #dentalClientName, #dentalAgeGroup, #dentalConcern")
    .forEach((element) => element.addEventListener("input", renderDentalReport));
  document.querySelectorAll("#dentalFindingGrid input, #dentalAgeGroup")
    .forEach((element) => element.addEventListener("change", renderDentalReport));
  document.querySelectorAll(".dental-view-btn").forEach((button) => {
    button.addEventListener("click", () => {
      dentalState.view = button.dataset.dentalView || "customer";
      document.querySelectorAll(".dental-view-btn").forEach((item) => item.classList.remove("is-active"));
      button.classList.add("is-active");
      renderDentalReport();
    });
  });
  renderDentalReport();
};

const loadImageElement = (src) => new Promise((resolve, reject) => {
  const image = new Image();
  if (/^https?:\/\//.test(src)) image.crossOrigin = "anonymous";
  image.onload = () => resolve(image);
  image.onerror = () => reject(new Error("图片读取失败"));
  image.src = src;
});

const readFileAsDataUrl = (file) => new Promise((resolve, reject) => {
  const reader = new FileReader();
  reader.onload = () => resolve(reader.result);
  reader.onerror = () => reject(new Error("照片读取失败"));
  reader.readAsDataURL(file);
});

const coverImage = (ctx, image, x, y, width, height) => {
  const scale = Math.max(width / image.width, height / image.height);
  const drawWidth = image.width * scale;
  const drawHeight = image.height * scale;
  const drawX = x + (width - drawWidth) / 2;
  const drawY = y + (height - drawHeight) / 2;
  ctx.drawImage(image, drawX, drawY, drawWidth, drawHeight);
};

const containImage = (ctx, image, x, y, width, height) => {
  const scale = Math.min(width / image.width, height / image.height);
  const drawWidth = image.width * scale;
  const drawHeight = image.height * scale;
  const drawX = x + (width - drawWidth) / 2;
  const drawY = y + (height - drawHeight) / 2;
  ctx.drawImage(image, drawX, drawY, drawWidth, drawHeight);
};

const drawCanvasLabel = (ctx, text, x, y, width = 150) => {
  ctx.fillStyle = "rgba(7, 18, 21, 0.72)";
  ctx.fillRect(x, y, width, 38);
  ctx.fillStyle = "#fff";
  ctx.font = "700 18px sans-serif";
  ctx.fillText(text, x + 14, y + 25);
};

const clamp = (value, min, max) => Math.min(Math.max(value, min), max);

const createTransparentImage = (width, height) => {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  return canvas.toDataURL("image/png");
};

const getToothTone = (r, g, b) => {
  const max = Math.max(r, g, b);
  const min = Math.min(r, g, b);
  const brightness = (r * 0.299) + (g * 0.587) + (b * 0.114);
  const saturation = max ? (max - min) / max : 0;
  const lipPink = r > 118 && r > g * 1.2 && r > b * 1.25;
  const darkMouth = brightness < 92;
  const toothLike = !lipPink
    && !darkMouth
    && brightness > 104
    && saturation < 0.48
    && r > 76
    && g > 68
    && b > 46
    && r - b < 112
    && r - g < 68;
  if (!toothLike) return 0;
  return clamp((brightness - 96) / 92, 0, 1) * clamp((0.56 - saturation) / 0.34, 0, 1);
};

const createTransparentToothMask = (patchCtx, size) => {
  const source = patchCtx.getImageData(0, 0, size, size);
  const candidate = new Uint8ClampedArray(size * size);
  let candidateCount = 0;
  let minX = size;
  let minY = size;
  let maxX = 0;
  let maxY = 0;

  for (let y = 0; y < size; y += 1) {
    const yRatio = y / size;
    for (let x = 0; x < size; x += 1) {
      const xRatio = x / size;
      const index = (y * size + x) * 4;
      const r = source.data[index];
      const g = source.data[index + 1];
      const b = source.data[index + 2];
      const max = Math.max(r, g, b);
      const min = Math.min(r, g, b);
      const brightness = (r * 0.299) + (g * 0.587) + (b * 0.114);
      const inMouthBand = xRatio > 0.16 && xRatio < 0.84 && yRatio > 0.34 && yRatio < 0.82;
      const looksLikeTooth = inMouthBand
        && brightness > 118
        && r > 92
        && g > 82
        && b > 58
        && max - min < 105
        && r - g < 62
        && r - b < 98;

      if (looksLikeTooth) {
        const pixel = y * size + x;
        candidate[pixel] = 255;
        candidateCount += 1;
        minX = Math.min(minX, x);
        minY = Math.min(minY, y);
        maxX = Math.max(maxX, x);
        maxY = Math.max(maxY, y);
      }
    }
  }

  const alphaCanvas = document.createElement("canvas");
  alphaCanvas.width = size;
  alphaCanvas.height = size;
  const alphaCtx = alphaCanvas.getContext("2d");
  const enoughSignal = candidateCount > size * size * 0.002;

  if (enoughSignal) {
    const alphaData = alphaCtx.createImageData(size, size);
    const padX = Math.round(size * 0.035);
    const padY = Math.round(size * 0.025);
    const left = clamp(minX - padX, 0, size - 1);
    const right = clamp(maxX + padX, 0, size - 1);
    const top = clamp(minY - padY, 0, size - 1);
    const bottom = clamp(maxY + padY, 0, size - 1);

    for (let y = 0; y < size; y += 1) {
      for (let x = 0; x < size; x += 1) {
        const pixel = y * size + x;
        if (!candidate[pixel] || x < left || x > right || y < top || y > bottom) continue;
        const index = pixel * 4;
        alphaData.data[index] = 255;
        alphaData.data[index + 1] = 255;
        alphaData.data[index + 2] = 255;
        alphaData.data[index + 3] = 255;
      }
    }
    alphaCtx.putImageData(alphaData, 0, 0);
  } else {
    alphaCtx.save();
    alphaCtx.fillStyle = "#fff";
    alphaCtx.translate(size / 2, size * 0.58);
    alphaCtx.scale(1, 0.34);
    alphaCtx.beginPath();
    alphaCtx.arc(0, 0, size * 0.28, 0, Math.PI * 2);
    alphaCtx.fill();
    alphaCtx.restore();
  }

  const expandedCanvas = document.createElement("canvas");
  expandedCanvas.width = size;
  expandedCanvas.height = size;
  const expandedCtx = expandedCanvas.getContext("2d");
  [-10, 0, 10].forEach((dx) => {
    [-10, 0, 10].forEach((dy) => {
      expandedCtx.drawImage(alphaCanvas, dx, dy);
    });
  });

  const softCanvas = document.createElement("canvas");
  softCanvas.width = size;
  softCanvas.height = size;
  const softCtx = softCanvas.getContext("2d");
  softCtx.filter = "blur(7px)";
  softCtx.drawImage(expandedCanvas, 0, 0);

  const maskCanvas = document.createElement("canvas");
  maskCanvas.width = size;
  maskCanvas.height = size;
  const maskCtx = maskCanvas.getContext("2d");
  maskCtx.fillStyle = "#fff";
  maskCtx.fillRect(0, 0, size, size);
  maskCtx.globalCompositeOperation = "destination-out";
  maskCtx.drawImage(softCanvas, 0, 0);

  return maskCanvas.toDataURL("image/png");
};

const createToothAlphaCanvas = async (maskSrc, width, height) => {
  const maskImage = await loadImageElement(maskSrc);
  const alphaCanvas = document.createElement("canvas");
  alphaCanvas.width = width;
  alphaCanvas.height = height;
  const alphaCtx = alphaCanvas.getContext("2d");
  alphaCtx.drawImage(maskImage, 0, 0, width, height);
  const alphaData = alphaCtx.getImageData(0, 0, width, height);
  for (let i = 0; i < alphaData.data.length; i += 4) {
    const alpha = 255 - alphaData.data[i + 3];
    alphaData.data[i] = 255;
    alphaData.data[i + 1] = 255;
    alphaData.data[i + 2] = 255;
    alphaData.data[i + 3] = alpha;
  }
  alphaCtx.putImageData(alphaData, 0, 0);
  return alphaCanvas;
};

const findAlphaBounds = (ctx, width, height, threshold = 24) => {
  const data = ctx.getImageData(0, 0, width, height).data;
  let minX = width;
  let minY = height;
  let maxX = 0;
  let maxY = 0;
  let count = 0;
  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      const alpha = data[((y * width + x) * 4) + 3];
      if (alpha <= threshold) continue;
      minX = Math.min(minX, x);
      minY = Math.min(minY, y);
      maxX = Math.max(maxX, x);
      maxY = Math.max(maxY, y);
      count += 1;
    }
  }
  if (!count) return null;
  return { x: minX, y: minY, width: maxX - minX + 1, height: maxY - minY + 1, count };
};

const createIteroStylePreview = async (patchSrc, maskSrc) => {
  if (!maskSrc) return patchSrc;
  const patchImage = await loadImageElement(patchSrc);
  const width = patchImage.width;
  const height = patchImage.height;
  const sourceCanvas = document.createElement("canvas");
  sourceCanvas.width = width;
  sourceCanvas.height = height;
  const sourceCtx = sourceCanvas.getContext("2d");
  sourceCtx.drawImage(patchImage, 0, 0);

  const alphaCanvas = await createToothAlphaCanvas(maskSrc, width, height);
  const alphaCtx = alphaCanvas.getContext("2d");
  const bounds = findAlphaBounds(alphaCtx, width, height);
  if (!bounds || bounds.width < 20 || bounds.height < 10) return createTransparentImage(width, height);

  const outputCanvas = document.createElement("canvas");
  outputCanvas.width = width;
  outputCanvas.height = height;
  const outputCtx = outputCanvas.getContext("2d");

  const sourceData = sourceCtx.getImageData(0, 0, width, height);
  const outputData = outputCtx.createImageData(width, height);
  const alphaData = alphaCtx.getImageData(0, 0, width, height);
  const toothMap = new Float32Array(width * height);
  let toothSignal = 0;

  for (let y = bounds.y; y < bounds.y + bounds.height; y += 1) {
    for (let x = bounds.x; x < bounds.x + bounds.width; x += 1) {
      const pixel = y * width + x;
      const index = pixel * 4;
      const maskAlpha = alphaData.data[index + 3] / 255;
      if (maskAlpha <= 0.04) continue;
      const tone = getToothTone(
        sourceData.data[index],
        sourceData.data[index + 1],
        sourceData.data[index + 2],
      );
      const edgeX = Math.min(x - bounds.x, bounds.x + bounds.width - 1 - x) / Math.max(1, bounds.width * 0.08);
      const edgeY = Math.min(y - bounds.y, bounds.y + bounds.height - 1 - y) / Math.max(1, bounds.height * 0.12);
      const feather = clamp(Math.min(edgeX, edgeY), 0, 1);
      const value = maskAlpha * tone * feather;
      toothMap[pixel] = value;
      toothSignal += value;
    }
  }

  if (toothSignal < bounds.count * 0.04) {
    return createTransparentImage(width, height);
  }

  const columns = 12;
  const centerY = bounds.y + bounds.height * 0.53;
  const archLift = bounds.height * 0.08;
  for (let y = bounds.y; y < bounds.y + bounds.height; y += 1) {
    for (let x = bounds.x; x < bounds.x + bounds.width; x += 1) {
      const pixel = y * width + x;
      const amount = toothMap[pixel];
      if (amount <= 0.02) continue;

      const index = pixel * 4;
      const xRatio = (x - bounds.x) / Math.max(1, bounds.width);
      const yRatio = (y - bounds.y) / Math.max(1, bounds.height);
      const arch = Math.sin(xRatio * Math.PI);
      const rowGuide = centerY - (arch * archLift);
      const rowSmooth = clamp(1 - Math.abs(y - rowGuide) / Math.max(1, bounds.height * 0.62), 0, 1);
      const sepWave = Math.abs(((xRatio * columns) % 1) - 0.5) * 2;
      const seam = sepWave > 0.9 ? (sepWave - 0.9) / 0.1 : 0;
      const baseR = sourceData.data[index];
      const baseG = sourceData.data[index + 1];
      const baseB = sourceData.data[index + 2];
      const brightness = (baseR * 0.299) + (baseG * 0.587) + (baseB * 0.114);
      const targetR = clamp(218 + rowSmooth * 18 - seam * 18, 0, 244);
      const targetG = clamp(204 + rowSmooth * 18 - seam * 16, 0, 236);
      const targetB = clamp(178 + rowSmooth * 16 - seam * 12, 0, 218);
      const blend = clamp(amount * (brightness > 154 ? 0.34 : 0.52), 0, 0.56);
      const lift = clamp((168 - brightness) * 0.22, 0, 22) * amount;

      outputData.data[index] = clamp((baseR * (1 - blend)) + (targetR * blend) + lift, 0, 246);
      outputData.data[index + 1] = clamp((baseG * (1 - blend)) + (targetG * blend) + lift, 0, 240);
      outputData.data[index + 2] = clamp((baseB * (1 - blend)) + (targetB * blend) + (lift * 0.72), 0, 224);
      outputData.data[index + 3] = Math.round(clamp(amount * 2.2, 0, 1) * 232);
    }
  }

  outputCtx.putImageData(outputData, 0, 0);
  return outputCanvas.toDataURL("image/png");
};

const createTeethPatch = async (src) => {
  const image = await loadImageElement(src);
  const sourceSize = Math.round(Math.min(image.width * 0.62, image.height * 0.4));
  const size = clamp(sourceSize, 180, Math.min(image.width, image.height));
  const x = clamp(Math.round((image.width - size) / 2), 0, image.width - size);
  const y = clamp(Math.round(image.height * 0.66 - size / 2), 0, image.height - size);
  const outputSize = 1024;
  const canvas = document.createElement("canvas");
  canvas.width = outputSize;
  canvas.height = outputSize;
  const ctx = canvas.getContext("2d");

  ctx.fillStyle = "#fff";
  ctx.fillRect(0, 0, outputSize, outputSize);
  ctx.drawImage(image, x, y, size, size, 0, 0, outputSize, outputSize);
  const mask = createTransparentToothMask(ctx, outputSize);

  return {
    image: canvas.toDataURL("image/jpeg", 0.92),
    mask,
    box: { x, y, width: size, height: size },
  };
};

const composeTeethPatch = async (baseSrc, patchSrc, box, maskSrc) => {
  if (!box) return patchSrc;
  const [baseImage, patchImage, maskImage] = await Promise.all([
    loadImageElement(baseSrc),
    loadImageElement(patchSrc),
    maskSrc ? loadImageElement(maskSrc) : Promise.resolve(null),
  ]);
  const canvas = document.createElement("canvas");
  canvas.width = baseImage.width;
  canvas.height = baseImage.height;
  const ctx = canvas.getContext("2d");
  ctx.drawImage(baseImage, 0, 0);

  const patchCanvas = document.createElement("canvas");
  patchCanvas.width = box.width;
  patchCanvas.height = box.height;
  const patchCtx = patchCanvas.getContext("2d");
  patchCtx.drawImage(patchImage, 0, 0, box.width, box.height);

  patchCtx.globalCompositeOperation = "destination-in";
  if (maskImage) {
    const alphaCanvas = document.createElement("canvas");
    alphaCanvas.width = box.width;
    alphaCanvas.height = box.height;
    const alphaCtx = alphaCanvas.getContext("2d");
    alphaCtx.drawImage(maskImage, 0, 0, box.width, box.height);
    const alphaData = alphaCtx.getImageData(0, 0, box.width, box.height);
    for (let i = 0; i < alphaData.data.length; i += 4) {
      alphaData.data[i] = 255;
      alphaData.data[i + 1] = 255;
      alphaData.data[i + 2] = 255;
      alphaData.data[i + 3] = 255 - alphaData.data[i + 3];
    }
    alphaCtx.putImageData(alphaData, 0, 0);
    patchCtx.drawImage(alphaCanvas, 0, 0);
  } else {
    patchCtx.save();
    patchCtx.translate(box.width / 2, box.height * 0.52);
    patchCtx.scale(1, 0.56);
    const radius = box.width * 0.46;
    const mask = patchCtx.createRadialGradient(0, 0, radius * 0.64, 0, 0, radius);
    mask.addColorStop(0, "rgba(0,0,0,1)");
    mask.addColorStop(0.72, "rgba(0,0,0,1)");
    mask.addColorStop(1, "rgba(0,0,0,0)");
    patchCtx.fillStyle = mask;
    patchCtx.fillRect(-box.width, -box.height, box.width * 2, box.height * 2);
    patchCtx.restore();
  }

  ctx.drawImage(patchCanvas, box.x, box.y);
  return canvas.toDataURL("image/jpeg", 0.92);
};

const drawSingleSmile = async (src, label = "已上传微笑照") => {
  if (!smileCanvas) return;
  const image = await loadImageElement(src);
  const ctx = smileCanvas.getContext("2d");
  const width = smileCanvas.width;
  const height = smileCanvas.height;
  const topBar = Math.max(42, Math.round(height * 0.1));
  const panelY = topBar;
  const panelH = height - topBar;

  ctx.clearRect(0, 0, width, height);
  ctx.fillStyle = "#eef7f8";
  ctx.fillRect(0, 0, width, height);

  ctx.fillStyle = "#16a7d4";
  ctx.fillRect(0, 0, width, topBar);
  ctx.fillStyle = "#fff";
  ctx.font = "700 20px sans-serif";
  ctx.fillText("深惠口腔 AI Smile Simulator", 22, 30);
  ctx.font = "600 14px sans-serif";
  ctx.fillText("提交手机号后，仅在本人原牙齿区域生成排齐参考", 22, Math.min(topBar - 10, 54));

  ctx.fillStyle = "#111";
  ctx.fillRect(0, panelY, width, panelH);
  coverImage(ctx, image, 0, panelY, width, panelH);
  drawCanvasLabel(ctx, label, 18, panelY + 16, 180);

  if (smileEmpty) smileEmpty.classList.add("is-hidden");
};

const drawSmileComparison = async (beforeSrc, afterSrc) => {
  if (!smileCanvas) return;
  const [beforeImage, afterImage] = await Promise.all([
    loadImageElement(beforeSrc),
    loadImageElement(afterSrc),
  ]);
  const ctx = smileCanvas.getContext("2d");
  const width = smileCanvas.width;
  const height = smileCanvas.height;
  const topBar = Math.max(42, Math.round(height * 0.1));
  const panelY = topBar;
  const panelH = height - topBar;
  const panelW = width / 3;

  ctx.clearRect(0, 0, width, height);
  ctx.fillStyle = "#eef7f8";
  ctx.fillRect(0, 0, width, height);

  ctx.fillStyle = "#16a7d4";
  ctx.fillRect(0, 0, width, topBar);
  ctx.fillStyle = "#fff";
  ctx.font = "700 20px sans-serif";
  ctx.fillText("AI Smile Outcome Preview", 22, 30);
  ctx.font = "600 14px sans-serif";
  ctx.fillText("仅处理本人原牙齿区域，脸型、嘴唇、表情保持不变", 22, Math.min(topBar - 10, 54));

  ctx.fillStyle = "#101314";
  ctx.fillRect(0, panelY, width, panelH);
  coverImage(ctx, beforeImage, 0, panelY, panelW, panelH);
  coverImage(ctx, afterImage, panelW, panelY, panelW, panelH);
  coverImage(ctx, afterImage, panelW * 2, panelY, panelW, panelH);

  ctx.fillStyle = "rgba(7, 14, 16, 0.28)";
  ctx.fillRect(panelW * 2, panelY, panelW, panelH);

  ctx.strokeStyle = "rgba(255,255,255,0.85)";
  ctx.lineWidth = 1.5;
  [panelW, panelW * 2].forEach((x) => {
    ctx.beginPath();
    ctx.moveTo(x, panelY);
    ctx.lineTo(x, height);
    ctx.stroke();
  });

  drawCanvasLabel(ctx, "原微笑照", 18, panelY + 14, 150);
  drawCanvasLabel(ctx, "模拟后", panelW + 18, panelY + 14, 140);
  drawCanvasLabel(ctx, "对比参考", (panelW * 2) + 18, panelY + 14, 150);

  if (smileEmpty) smileEmpty.classList.add("is-hidden");
};

const prepareSmilePhoto = async (file) => {
  if (!file || !file.type.startsWith("image/")) {
    throw new Error("请选择一张清晰的微笑照片");
  }

  const rawDataUrl = await readFileAsDataUrl(file);
  const image = await loadImageElement(rawDataUrl);
  const maxEdge = 1536;
  const scale = Math.min(1, maxEdge / Math.max(image.width, image.height));
  const width = Math.max(1, Math.round(image.width * scale));
  const height = Math.max(1, Math.round(image.height * scale));
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#fff";
  ctx.fillRect(0, 0, width, height);
  ctx.drawImage(image, 0, 0, width, height);
  return canvas.toDataURL("image/jpeg", 0.9);
};

const useSmilePhoto = async (file) => {
  const dataUrl = await prepareSmilePhoto(file);
  const teethPatch = await createTeethPatch(dataUrl);
  selectedSmileImage = dataUrl;
  selectedTeethPatchImage = teethPatch.image;
  selectedTeethMaskImage = teethPatch.mask;
  selectedTeethPatchBox = teethPatch.box;
  generatedSmileImage = "";
  dentalState.photoCount = 1;
  updatePhotoLimitedFinding(true);
  renderDentalReport();
  await drawSingleSmile(selectedSmileImage);
  setSmileStatus("照片已选择。系统已锁定原牙齿位置，只在牙齿区域做排齐模拟。");
};

if (smileUpload) {
  smileUpload.addEventListener("change", async () => {
    const file = smileUpload.files && smileUpload.files[0];
    if (!file) return;
    try {
      setSmileStatus("照片读取中，请稍等...");
      await useSmilePhoto(file);
    } catch (error) {
      setSmileStatus(error.message || "照片读取失败，请换一张正面露齿微笑照。");
    }
  });
}

if (smileDemo) {
  smileDemo.addEventListener("click", async () => {
    try {
      setSmileStatus("示例照片载入中...");
      const response = await fetch("assets/images/doctors-champagne/meituan-doctor-4.jpg");
      const blob = await response.blob();
      const file = new File([blob], "demo-smile.jpg", { type: blob.type || "image/jpeg" });
      await useSmilePhoto(file);
    } catch {
      setSmileStatus("示例照片暂时无法载入，请直接上传一张微笑照。");
    }
  });
}

const orthoForm = document.querySelector(".ortho-form");
if (orthoForm) {
  orthoForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const phoneInput = orthoForm.querySelector("input[name='phone']");
    const interestInput = orthoForm.querySelector("input[name='interest']");
    const phone = phoneInput?.value.trim() || "";
    const problem = interestInput?.value.trim() || "我想领取AI微笑报告和1000元正畸优惠券";
    const submitButton = orthoForm.querySelector("button[type='submit']");
    const button = submitButton?.querySelector("span");
    const couponResult = orthoForm.querySelector("#couponResult");
    if (!phone) {
      if (button) button.textContent = "请填写手机号";
      if (couponResult) couponResult.innerHTML = "";
      return;
    }
    if (!selectedSmileImage) {
      if (button) button.textContent = "先上传照片";
      if (couponResult) {
        couponResult.innerHTML = `
          <strong>还差一张微笑照</strong>
          <span>请先在左侧上传正面露齿微笑照，AI才能把牙齿自然P整齐。</span>
        `;
      }
      document.querySelector("#smile-preview")?.scrollIntoView({ behavior: "smooth", block: "center" });
      return;
    }

    if (button) button.textContent = "AI生成中";
    if (submitButton) submitButton.disabled = true;
    if (couponResult) {
      couponResult.innerHTML = `
        <strong>正在生成牙齿排齐预览</strong>
        <span>系统会像口扫模拟一样，只在原牙齿区域内做排齐参考，不替换嘴巴和脸。</span>
      `;
    }
    try {
      const localPreviewPatch = await createIteroStylePreview(
        selectedTeethPatchImage || selectedSmileImage,
        selectedTeethMaskImage,
      );
      generatedSmileImage = await composeTeethPatch(
        selectedSmileImage,
        localPreviewPatch,
        selectedTeethPatchBox,
        selectedTeethMaskImage,
      );
      await drawSmileComparison(selectedSmileImage, generatedSmileImage);
      setSmileStatus("iTero风格牙列预览已生成：脸、嘴唇和表情不变，只在原牙齿区域排齐。");
      if (couponResult) {
        couponResult.innerHTML = `
          <strong>牙列排齐预览已生成</strong>
          <span>这是按原牙齿位置生成的沟通参考图，后续可由医生结合口扫确认方案。</span>
        `;
      }

      const data = await submitSmileReport({
        phone,
        interest: problem,
        image: selectedTeethPatchImage || selectedSmileImage,
        mask: selectedTeethMaskImage,
        previewMode: "itero-style-local-first",
      });
      if (button) button.textContent = "已生成";
      if (couponResult) {
        couponResult.innerHTML = `
          <strong>牙列排齐预览已生成</strong>
          <span>${escapeHtml(data.message || "手机号已记录，1000元正畸优惠券已锁定。")}</span>
          <em>券码：${escapeHtml(data.couponCode)}</em>
          <small>后台客资编号：${escapeHtml(data.lead.id.slice(0, 8))}</small>
        `;
      }
    } catch (error) {
      const data = error.data || {};
      if (generatedSmileImage) {
        if (button) button.textContent = "已生成";
        setSmileStatus("牙列排齐预览已生成；AI云端增强暂时繁忙，但手机号和优惠券已记录。");
      } else if (button) {
        button.textContent = "重新生成";
        setSmileStatus("暂时没有生成图片，请换一张更清晰的露齿微笑照。");
      }
      if (couponResult) {
        couponResult.innerHTML = `
          <strong>${generatedSmileImage ? "牙列预览已显示" : "还没有生成整齐牙效果"}</strong>
          <span>${escapeHtml(error.message || "暂时提交失败，请稍后再试。")}</span>
          ${data.couponCode ? `<em>券码：${escapeHtml(data.couponCode)}</em>` : ""}
          ${data.lead?.id ? `<small>手机号已记录，后台客资编号：${escapeHtml(data.lead.id.slice(0, 8))}</small>` : ""}
        `;
      }
    } finally {
      if (submitButton) submitButton.disabled = false;
    }
  });
}

const counters = document.querySelectorAll("[data-count]");
const formatNumber = (value) => {
  if (value >= 1000000) return `${Math.round(value / 10000)}万+`;
  if (value >= 10000) return `${Math.round(value / 10000)}万+`;
  return `${value}+`;
};

const animateCounter = (element) => {
  const target = Number(element.dataset.count);
  const duration = 1200;
  const startedAt = performance.now();

  const tick = (now) => {
    const progress = Math.min((now - startedAt) / duration, 1);
    const eased = 1 - Math.pow(1 - progress, 3);
    element.textContent = formatNumber(Math.round(target * eased));
    if (progress < 1) requestAnimationFrame(tick);
  };

  requestAnimationFrame(tick);
};

const observer = new IntersectionObserver((entries) => {
  entries.forEach((entry) => {
    if (entry.isIntersecting && !entry.target.dataset.done) {
      entry.target.dataset.done = "true";
      animateCounter(entry.target);
    }
  });
}, { threshold: 0.45 });

counters.forEach((counter) => observer.observe(counter));
initDentalReportHook();
bootIcons();

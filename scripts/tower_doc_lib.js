// سند کارکردها و قابلیت‌های سامانهٔ بازار برج — docx فارسی RTL
// Recipe: R1 (mirrored RTL) + Palette DM-1 (Deep Cyan — tech) + Report scene
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  ImageRun, PageBreak, Header, Footer, PageNumber, NumberFormat,
  AlignmentType, HeadingLevel, WidthType, BorderStyle, ShadingType,
  SectionType, TableLayoutType, TableOfContents,
} = require("docx");
const fs = require("fs");

// ── Palette DM-1 (Deep Cyan) ──
const P = {
  bg: "162235", titleColor: "FFFFFF", subtitleColor: "B0B8C0",
  metaColor: "90989F", footerColor: "687078", accent: "37DCF2",
  primary: "0A1628", body: "000000",
  table: { headerBg: "1B6B7A", headerText: "FFFFFF", innerLine: "C8DDE2", surface: "EDF3F5" },
};
const FONT = { ascii: "Tahoma", hAnsi: "Tahoma", cs: "Tahoma", eastAsia: "Tahoma" };

const NB = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const noBorders = { top: NB, bottom: NB, left: NB, right: NB };
const allNoBorders = { ...noBorders, insideHorizontal: NB, insideVertical: NB };

// ── RTL helpers ──
function rtext(text, opts = {}) {
  return new TextRun({ text, rightToLeft: true, font: FONT, ...opts });
}
function body(text, opts = {}) {
  return new Paragraph({
    bidirectional: true, alignment: AlignmentType.JUSTIFIED,
    spacing: { line: 312, after: 120 },
    children: [rtext(text, { size: 24, color: "000000", ...opts.run })],
    ...opts.para,
  });
}
function h1(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_1, bidirectional: true,
    spacing: { before: 360, after: 160, line: 340, lineRule: "atLeast" },
    children: [rtext(text, { size: 32, bold: true, color: P.primary })],
  });
}
function h2(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_2, bidirectional: true,
    spacing: { before: 240, after: 120, line: 320, lineRule: "atLeast" },
    children: [rtext(text, { size: 28, bold: true, color: P.primary })],
  });
}
function caption(text) {
  return new Paragraph({
    bidirectional: true, alignment: AlignmentType.CENTER,
    spacing: { before: 80, after: 240, line: 312 },
    children: [rtext(text, { size: 21, color: "555555" })],
  });
}

// ── RTL table (Horizontal-Only style, DM-1 tokens) ──
function cell(text, { header = false, w = 30, fill } = {}) {
  return new TableCell({
    width: { size: w, type: WidthType.PERCENTAGE },
    shading: fill ? { type: ShadingType.CLEAR, fill } : undefined,
    margins: { top: 60, bottom: 60, left: 120, right: 120 },
    children: [new Paragraph({
      bidirectional: true, spacing: { line: 312 },
      children: [rtext(text, { size: 21, bold: header, color: header ? P.table.headerText : "000000" })],
    })],
  });
}
function table(headers, rows, widths) {
  return new Table({
    visuallyRightToLeft: true,
    width: { size: 100, type: WidthType.PERCENTAGE },
    layout: TableLayoutType.FIXED,
    borders: {
      top: { style: BorderStyle.SINGLE, size: 2, color: P.table.headerBg },
      bottom: { style: BorderStyle.SINGLE, size: 2, color: P.table.headerBg },
      left: NB, right: NB,
      insideHorizontal: { style: BorderStyle.SINGLE, size: 1, color: P.table.innerLine },
      insideVertical: NB,
    },
    rows: [
      new TableRow({
        tableHeader: true, cantSplit: true,
        children: headers.map((t, i) => cell(t, { header: true, w: widths[i], fill: P.table.headerBg })),
      }),
      ...rows.map((r, ri) => new TableRow({
        cantSplit: true,
        children: r.map((t, i) => cell(t, { w: widths[i], fill: ri % 2 === 0 ? P.table.surface : "FFFFFF" })),
      })),
    ],
  });
}
function tableTitle(text) {
  return new Paragraph({
    bidirectional: true, keepNext: true, spacing: { before: 160, after: 80, line: 312 },
    children: [rtext(text, { size: 21, bold: true, color: "333333" })],
  });
}

// ── Figure (screenshot) — PNG dims parsed from buffer ──
function figure(path, capText, displayWidth = 520) {
  const buf = fs.readFileSync(path);
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  const dh = Math.round(displayWidth * (h / w));
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 160 },
      children: [new ImageRun({ data: buf, transformation: { width: displayWidth, height: dh }, type: "png" })],
    }),
    caption(capText),
  ];
}

// ── Cover title layout (Persian width-aware) ──
function estimateFaWidth(text, pt) {
  let w = 0;
  for (const ch of text) w += /[\u0600-\u06FF\u200c ]/.test(ch) ? pt * 11.5 : pt * 11;
  return w;
}
function splitFaLines(title, maxW, pt) {
  if (estimateFaWidth(title, pt) <= maxW) return [title];
  const words = title.split(" ");
  const lines = []; let cur = "";
  for (const wd of words) {
    const t = cur ? cur + " " + wd : wd;
    if (estimateFaWidth(t, pt) > maxW && cur) { lines.push(cur); cur = wd; } else cur = t;
  }
  if (cur) lines.push(cur);
  if (lines.length > 1 && lines[lines.length - 1].length <= 4) {
    const last = lines.pop(); lines[lines.length - 1] += " " + last;
  }
  return lines;
}
function calcTitleLayoutFa(title, maxW, preferredPt = 40, minPt = 24) {
  let pt = preferredPt, lines;
  while (pt >= minPt) {
    lines = splitFaLines(title, maxW, pt);
    if (lines.length <= 3) break;
    pt -= 2;
  }
  if (!lines || lines.length > 3) { lines = splitFaLines(title, maxW, minPt); pt = minPt; }
  return { titlePt: pt, titleLines: lines };
}
function calcCoverSpacing(p) {
  const { titleLineCount = 1, titlePt = 36, hasSubtitle = false, hasEnglishLabel = false,
    metaLineCount = 0, fixedHeight = 800, pageHeight = 16838 } = p;
  const SAFETY = 1200;
  const usable = pageHeight - SAFETY;
  const contentH = titleLineCount * (titlePt * 23 + 200)
    + (hasSubtitle ? 12 * 23 + 600 : 0) + (hasEnglishLabel ? 9 * 23 + 600 : 0)
    + metaLineCount * (10 * 23 + 100) + fixedHeight + 3 * 300;
  const remaining = Math.max(usable - contentH, 400);
  const FOOTER_MIN = 800;
  const rawTop = Math.floor(remaining * 0.45), rawBottom = Math.floor(remaining * 0.45);
  const bottomSpacing = Math.max(rawBottom, FOOTER_MIN);
  const topSpacing = Math.max(rawTop - Math.max(0, FOOTER_MIN - rawBottom), 400);
  return { topSpacing, bottomSpacing };
}

// ── Cover R1 mirrored (RTL) ──
function buildCoverR1RTL(cfg) {
  const padL = 1200, padR = 800;
  const availableWidth = 11906 - padL - padR - 300;
  const { titlePt, titleLines } = calcTitleLayoutFa(cfg.title, availableWidth, 40, 24);
  const titleSize = titlePt * 2;
  const spacing = calcCoverSpacing({
    titleLineCount: titleLines.length, titlePt,
    hasSubtitle: !!cfg.subtitle, hasEnglishLabel: !!cfg.englishLabel,
    metaLineCount: (cfg.metaLines || []).length, fixedHeight: 400,
  });
  const accentRight = { style: BorderStyle.SINGLE, size: 8, color: P.accent, space: 12 };
  const children = [];
  children.push(new Paragraph({ spacing: { before: spacing.topSpacing } }));
  // English label — right aligned with accent bottom border
  children.push(new Paragraph({
    alignment: AlignmentType.RIGHT, indent: { left: padR, right: padL },
    spacing: { after: 500 },
    border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: P.accent, space: 8 } },
    children: [new TextRun({ text: cfg.englishLabel.split("").join("  "), size: 18,
      color: P.accent, font: { ascii: "Tahoma", hAnsi: "Tahoma" }, characterSpacing: 40 })],
  }));
  for (let i = 0; i < titleLines.length; i++) {
    children.push(new Paragraph({
      bidirectional: true, indent: { right: padL, left: padR },
      spacing: { after: i < titleLines.length - 1 ? 100 : 300, line: Math.ceil(titlePt * 23), lineRule: "atLeast" },
      children: [rtext(titleLines[i], { size: titleSize, bold: true, color: P.titleColor })],
    }));
  }
  children.push(new Paragraph({
    bidirectional: true, indent: { right: padL, left: padR }, spacing: { after: 800, line: 340, lineRule: "atLeast" },
    children: [rtext(cfg.subtitle, { size: 24, color: P.subtitleColor })],
  }));
  for (const line of (cfg.metaLines || [])) {
    children.push(new Paragraph({
      bidirectional: true, indent: { right: padL + 200, left: padR }, spacing: { after: 80, line: 300, lineRule: "atLeast" },
      border: { right: accentRight },
      children: [rtext(line, { size: 24, color: P.metaColor })],
    }));
  }
  children.push(new Paragraph({ spacing: { before: spacing.bottomSpacing } }));
  children.push(new Paragraph({
    bidirectional: true, indent: { right: padL, left: padR },
    border: { top: { style: BorderStyle.SINGLE, size: 2, color: P.accent, space: 8 } },
    spacing: { before: 200 },
    children: [
      rtext(cfg.footerRight || "", { size: 16, color: P.footerColor }),
      new TextRun({ text: "                                        ", font: FONT, size: 16, color: P.footerColor }),
      new TextRun({ text: cfg.footerLeft || "", size: 16, color: P.footerColor, font: { ascii: "Tahoma", hAnsi: "Tahoma" } }),
    ],
  }));
  return [new Table({
    width: { size: 100, type: WidthType.PERCENTAGE },
    layout: TableLayoutType.FIXED, borders: allNoBorders,
    rows: [new TableRow({
      height: { value: 16838, rule: "exact" },
      children: [new TableCell({
        shading: { type: ShadingType.CLEAR, fill: P.bg }, borders: noBorders, verticalAlign: "top",
        children,
      })],
    })],
  })];
}

const SHOT = "/home/z/my-project/download/screenshots-v1.5";

module.exports = { Document, Packer, Paragraph, TextRun, PageBreak, Header, Footer, PageNumber, NumberFormat, AlignmentType, SectionType, TableOfContents, HeadingLevel, P, FONT, rtext, body, h1, h2, caption, table, tableTitle, figure, buildCoverR1RTL, SHOT };

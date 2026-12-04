// Final Report template (2 Dec 2026): formatting, Table 1, figures, captions and the References page.
//   node tools/build_report_template.js   -> outputs/final_report/Final_Report_template.docx
// The team writes every highlighted [bracket]; nothing here is report prose (competition AI rule).
// Format from the instructions: Times New Roman 12, double-spaced (tables and graphics single), 1-inch margins,
// page numbers bottom left, US Letter. Figures: outputs/final_report/fig*.png (python tools/final_report_pack.py).
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, Footer, AlignmentType, PageNumber,
  WidthType, BorderStyle, HeadingLevel, PageBreak, LineRuleType,
} = require("docx");

const ROOT = path.resolve(__dirname, "..");
const OUT = path.join(ROOT, "outputs", "final_report");
const FONT = "Times New Roman";
const DOUBLE = { line: 480, lineRule: LineRuleType.AUTO, before: 0, after: 0 };
const SINGLE = { line: 240, lineRule: LineRuleType.AUTO, before: 0, after: 0 };

const todo = (text) => new TextRun({ text: `[${text}]`, highlight: "yellow" });
const para = (children, opts = {}) => new Paragraph({ children, spacing: DOUBLE, ...opts });
const body = (text) => para([todo(text)], { indent: { firstLine: 720 } });
const h1 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(text)] });
const h2 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(text)] });

function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20), data: b };
}

let figNo = 0;
function figure(file, title, note) {
  figNo += 1;
  const { w, h, data } = pngSize(path.join(OUT, file));
  const width = 624; // 6.5 inches at 96 px per inch
  return [
    new Paragraph({ spacing: { ...SINGLE, before: 240 }, keepNext: true, children: [new TextRun({ text: `Figure ${figNo}`, bold: true })] }),
    new Paragraph({ spacing: { ...SINGLE, after: 120 }, keepNext: true, children: [new TextRun({ text: title, italics: true })] }),
    new Paragraph({ spacing: SINGLE, keepNext: true, children: [new ImageRun({ type: "png", data, transformation: { width, height: Math.round(width * h / w) } })] }),
    new Paragraph({ spacing: { ...SINGLE, after: 240 }, children: [new TextRun({ text: "Note. ", italics: true }), new TextRun(note)] }),
  ];
}

function holdingsTable() {
  const rows = [];
  for (const line of fs.readFileSync(path.join(ROOT, "outputs/portfolio/final_report_holdings_table.md"), "utf8").split("\n")) {
    const c = line.trim().replace(/^\||\|$/g, "").split("|").map((s) => s.trim().replace(/\*\*/g, ""));
    if (c.length === 5 && (c[3].startsWith("$") || c[0] === "Total")) rows.push(c);
  }
  const widths = [2200, 3050, 1700, 1410, 1000]; // DXA, sums to 9360 (6.5 inches); wide ticker column for the bond symbols
  const none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
  const rule = { style: BorderStyle.SINGLE, size: 6, color: "000000" };
  const cell = (text, i, { bold = false, top = false, bottom = false } = {}) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA },
    borders: { top: top ? rule : none, bottom: bottom ? rule : none, left: none, right: none },
    margins: { top: 20, bottom: 20, left: 60, right: 60 },
    children: [new Paragraph({ spacing: SINGLE, alignment: i >= 3 ? AlignmentType.RIGHT : AlignmentType.LEFT,
                               children: [new TextRun({ text, bold })] })],
  });
  const head = ["Ticker", "Name of investment", "Asset type", "Amount", "%"];
  const trs = [new TableRow({ tableHeader: true, children: head.map((t, i) => cell(t, i, { bold: true, top: true, bottom: true })) })];
  rows.forEach((r, k) => {
    const total = r[0] === "Total";
    trs.push(new TableRow({ children: r.map((t, i) => cell(t, i, { bold: total, top: total, bottom: total || k === rows.length - 1 })) }));
  });
  return new Table({ width: { size: 9360, type: WidthType.DXA }, columnWidths: widths, rows: trs });
}

function references() {
  const md = fs.readFileSync(path.join(ROOT, "docs/final_report_references_APA.md"), "utf8");
  const list = md.split("## Reference list (alphabetical)")[1].split("## Company sources")[0];
  const out = [];
  for (const raw of list.split("\n")) {
    const line = raw.trim();
    if (!line) continue;
    const m = line.match(/^(.*?)(\s\((?:CHECK|one entry|VXUS|the 4\.94%|inflation)[^]*\))$/);
    const main = m ? m[1] : line;
    const runs = main.split("*").map((s, i) => new TextRun({ text: s, italics: i % 2 === 1 }));
    if (m) runs.push(new TextRun({ text: m[2], highlight: "yellow" }));
    out.push(new Paragraph({ spacing: DOUBLE, indent: { left: 720, hanging: 720 }, children: runs }));
  }
  out.push(para([todo("Add one entry per company filing cited and one per AI tool teammates used; delete entries the report does not cite (docs/final_report_references_APA.md)")],
                { indent: { left: 720, hanging: 720 } }));
  return out;
}

const SIM = "Simulation results do not prove future outcomes.";
const children = [
  // ---------- title page ----------
  ...Array(3).fill(para([new TextRun("")])),
  para([todo("Report title (the team's own)")], { alignment: AlignmentType.CENTER }),
  para([new TextRun("Wharton Global Youth Program Investment Competition 2026–27: Final Report")], { alignment: AlignmentType.CENTER }),
  para([new TextRun("")]),
  para([new TextRun("Team: "), todo("team name")], { alignment: AlignmentType.CENTER }),
  para([new TextRun("Members: "), todo("member names")], { alignment: AlignmentType.CENTER }),
  para([new TextRun("Advisor: "), todo("advisor's first and last name")], { alignment: AlignmentType.CENTER }),
  para([new TextRun("WInS username: "), todo("username")], { alignment: AlignmentType.CENTER }),
  para([new TextRun("December 4, 2026")], { alignment: AlignmentType.CENTER }),
  new Paragraph({ children: [new PageBreak()] }),

  // ---------- Section 2 ----------
  h1("Portfolio Implementation"),
  body("2-3 pages in the team's words: how construction, allocation, diversification and the key holdings reflect the IPS and Laura's goals. Facts: outputs/final_report/fact_pack.md, Section 2 (2.2 sleeves vs targets, 2.3 diversification and look-through, 2.4 risk shares, 2.5 each stock vs its sector, 2.6 country grades, 2.8 Wolters Kluwer in depth, 2.9 the ladder)"),
  new Paragraph({ spacing: { ...SINGLE, before: 240 }, keepNext: true, children: [new TextRun({ text: "Table 1", bold: true })] }),
  new Paragraph({ spacing: { ...SINGLE, after: 120 }, keepNext: true, children: [new TextRun({ text: "Holdings at the Original $300,000", italics: true })] }),
  holdingsTable(),
  new Paragraph({ spacing: { ...SINGLE, before: 60, after: 240 }, children: [new TextRun({ text: "Note. ", italics: true }),
    new TextRun("Amounts at the prices paid in WInS (6 November 2026 positions), scaled to the original $300,000; cash is the remainder after purchases and commissions.")] }),
  ...figure("fig1_allocation.png", "The WInS Portfolio at the Original $300,000, by Sleeve",
            "Treasury ladder: five iBonds term funds and five Treasury bonds matched to the 2033-2042 payments. Data from Table 1."),
  ...figure("fig6_risk_vs_money.png", "Where the Money Is and Where the Risk Comes From",
            "Share of risk = each sleeve's contribution to portfolio variance, from 60 monthly returns (November 2021 to October 2026; Yahoo, 2026). IEF stands in for the Treasury ladder, which is held to maturity. Past volatility does not predict future volatility."),
  body("Optional exhibits if space allows: the efficient-frontier diagnostic (outputs/final_report/fig7_frontier.png) and the stock-by-sector table (fact pack 2.5)"),

  // ---------- Section 3 ----------
  new Paragraph({ children: [new PageBreak()] }),
  h1("Integrated Recommendation and Reflection"),
  body("6-8 pages. All projections use Laura's $300,000 (2027) and $150,000 (2028), never WInS gains or losses. Facts: fact pack Section 3"),
  h2("Supporting the Ten-Year Commitment"),
  body("Team writes: the floor rule and why the payments come first (fact pack 3.1: reserve $401,623, breach point -47.4%, all payments funded in 100.00% of paths on the 1940-2025 history; 95.32% with the Depression as a sensitivity)"),
  ...figure("fig2_wealth_floor.png", "Projected Wealth and the Floor, 2027-2033",
            `Laura's plan ($300,000 in 2027 and $150,000 in 2028); 10,000 simulated paths from 5-year blocks of S&P 500 returns for 1940-2025, the Great Depression excluded (Damodaran, 2019; YCharts, 2026), average set to 6.95%. ${SIM}`),
  h2("Investing the 2028 Contribution"),
  body("Team writes: the plan to invest the $150,000 contribution of 2028 in the finalists; they are not in Table 1 (fact pack 3.8)"),
  h2("The Operating Reserve"),
  body("Team writes: forming the reserve in January 2033 and paying ten $50,000 payments (fact pack 3.1 run-off table, 2.9 ladder)"),
  ...figure("fig5_reserve.png", "The Operating Reserve Paying Ten $50,000 Payments, 2033-2042",
            "Reserve of $401,623 at the start of 2033 earning the locked-in 5.24% ladder yield; each bar is the balance just before that year's payment."),
  h2("A Responsible Facility Contribution"),
  body("Team writes: how much of the 2033 leftover to contribute and the hold-back kept for flexibility (fact pack 3.2 explains the hold-back and what it protects against; the level is the team's decision)"),
  ...figure("fig3_leftover_2033.png", "The 2033 Facility Contribution at Each Hold-Back",
            `Contribution after the reserve and the first payment, keeping 0%, 10% or 20% back; thin line 10th to 90th percentile, thick line 25th to 75th, dot the median, black tick the 5th percentile; 1940-2025 history. ${SIM}`),
  h2("The 2031 Range and Our Confidence"),
  body("Team writes: the minimum ('at least') 2033 contribution as it would be presented in 2031, its confidence level (90% or 95%) and what could move it (fact pack 3.3)"),
  ...figure("fig4_range_2031.png", "The Minimum 2033 Contribution as It Would Look From the Start of 2031",
            `From three possible 2031 balances (weak, typical and strong markets to 2031), no hold-back; line 10th to 90th percentile, dot the median, black tick the 5th percentile; the labels give the minimum at 90% and 95% confidence; 1940-2025 history. ${SIM}`),
  h2("Language for Co-Sponsors"),
  body("Team writes the language; the numbers it needs are in fact pack 3.5"),
  h2("Assumptions, Uncertainties and Limitations"),
  body("Team writes (fact pack 3.6)"),
  ...figure("fig8_replays.png", "Crash Replays: Historical Crashes Placed Just Before 2033",
            "Deterministic stress tests: the actual crash years replace 2030-2032; all other years earn 5.5%. The reverse stress (-50% in 2032) is the only case that leaves the payments short."),
  h2("What to Monitor as 2031 and 2033 Approach"),
  body("Team writes; any limits are the team's student judgments (fact pack 3.7)"),
  h2("Team Reflection"),
  body("Team writes: research, collaboration, disagreements, decisions and learning; include how generative AI was used, in the team's words (docs/final_report_references_APA.md, 'How to cite AI use')"),

  // ---------- References ----------
  new Paragraph({ children: [new PageBreak()] }),
  h1("References"),
  ...references(),
];

const doc = new Document({
  creator: "Team", title: "Final Report template",
  styles: {
    default: { document: { run: { font: FONT, size: 24 }, paragraph: { spacing: DOUBLE } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 24, bold: true, color: "000000" },
        paragraph: { alignment: AlignmentType.CENTER, spacing: DOUBLE, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 24, bold: true, color: "000000" },
        paragraph: { alignment: AlignmentType.LEFT, spacing: DOUBLE, keepNext: true, outlineLevel: 1 } },
    ],
  },
  sections: [{
    properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.LEFT, children: [new TextRun({ children: [PageNumber.CURRENT] })] })] }) },
    children,
  }],
});

Packer.toBuffer(doc).then((buf) => {
  const out = path.join(OUT, "Final_Report_template.docx");
  fs.writeFileSync(out, buf);
  console.log("wrote", out);
});

// Final Report working draft (4 Dec 2026): node tools/build_report_draft.js -> outputs/final_report/Final_Report_DRAFT.docx
// Everything factual is filled in (numbers from outputs/final_report/key_numbers.json, written by tools/final_report_pack.py;
// finalists from docs/finalists_2026-11-19.md). Yellow lines = what the team writes, with a word budget; the plain bullets
// under each are the facts for that paragraph, to be turned into the team's own prose and then deleted (competition AI rule).
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, Footer, AlignmentType, PageNumber,
  WidthType, BorderStyle, HeadingLevel, PageBreak, LineRuleType, LevelFormat,
} = require("docx");

const ROOT = path.resolve(__dirname, "..");
const OUT = path.join(ROOT, "outputs", "final_report");
const K = JSON.parse(fs.readFileSync(path.join(OUT, "key_numbers.json"), "utf8"));
const FONT = "Times New Roman";
const DOUBLE = { line: 480, lineRule: LineRuleType.AUTO, before: 0, after: 0 };
const SINGLE = { line: 240, lineRule: LineRuleType.AUTO, before: 0, after: 0 };
const $ = (x) => "$" + Math.round(x).toLocaleString("en-US");
const pc = (x, d = 1) => (100 * x).toFixed(d) + "%";

const hl = (text) => new TextRun({ text, highlight: "yellow" });
const para = (children, opts = {}) => new Paragraph({ children, spacing: DOUBLE, ...opts });
const write = (text) => new Paragraph({ spacing: { ...SINGLE, before: 200, after: 80 }, keepNext: true, children: [hl(`[Write: ${text}]`)] });
const bullet = (text) => new Paragraph({ numbering: { reference: "facts", level: 0 }, spacing: { ...SINGLE, after: 40 }, children: [new TextRun(text)] });
const typeHere = () => para([hl("[Type this paragraph here in your own words; it is already double-spaced Times New Roman 12]")], { indent: { firstLine: 720 } });
const facts = (list, slot = true) => [...list.map(bullet), ...(slot ? [typeHere()] : [])];
const h1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const h2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const brk = () => new Paragraph({ children: [new PageBreak()] });

let figNo = 0;
function figure(file, title, note) {
  figNo += 1;
  const b = fs.readFileSync(path.join(OUT, file));
  const w = b.readUInt32BE(16), h = b.readUInt32BE(20), width = 624;
  return [
    new Paragraph({ spacing: { ...SINGLE, before: 240 }, keepNext: true, children: [new TextRun({ text: `Figure ${figNo}`, bold: true })] }),
    new Paragraph({ spacing: { ...SINGLE, after: 120 }, keepNext: true, children: [new TextRun({ text: title, italics: true })] }),
    new Paragraph({ spacing: SINGLE, keepNext: true, children: [new ImageRun({ type: "png", data: b, transformation: { width, height: Math.round(width * h / w) } })] }),
    new Paragraph({ spacing: { ...SINGLE, after: 240 }, children: [new TextRun({ text: "Note. ", italics: true }), new TextRun(note + AI_CREDIT)] }),
  ];
}
// Wharton AI policy: AI-generated material must be cited like any other reference
const AI_CREDIT = " Produced with Claude (Anthropic, 2026) from the team's model outputs.";

function table(no, title, head, rows, widths, note, rightFrom = 1) {
  const none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
  const rule = { style: BorderStyle.SINGLE, size: 6, color: "000000" };
  const cell = (text, i, { bold = false, top = false, bottom = false } = {}) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA },
    borders: { top: top ? rule : none, bottom: bottom ? rule : none, left: none, right: none },
    margins: { top: 20, bottom: 20, left: 60, right: 60 },
    children: [new Paragraph({ spacing: SINGLE, alignment: i >= rightFrom ? AlignmentType.RIGHT : AlignmentType.LEFT,
      children: [String(text).startsWith("[") ? hl(String(text)) : new TextRun({ text: String(text), bold })] })],
  });
  const trs = [new TableRow({ tableHeader: true, children: head.map((t, i) => cell(t, i, { bold: true, top: true, bottom: true })) })];
  rows.forEach((r, k) => {
    const total = r[0] === "Total";
    trs.push(new TableRow({ children: r.map((t, i) => cell(t, i, { bold: total, top: total, bottom: total || k === rows.length - 1 })) }));
  });
  return [
    new Paragraph({ spacing: { ...SINGLE, before: 240 }, keepNext: true, children: [new TextRun({ text: `Table ${no}`, bold: true })] }),
    new Paragraph({ spacing: { ...SINGLE, after: 120 }, keepNext: true, children: [new TextRun({ text: title, italics: true })] }),
    new Table({ width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA }, columnWidths: widths, rows: trs }),
    new Paragraph({ spacing: { ...SINGLE, before: 60, after: 240 }, children: [new TextRun({ text: "Note. ", italics: true }), new TextRun(note)] }),
  ];
}

// ---------- data ----------
const holdings = [];
for (const line of fs.readFileSync(path.join(ROOT, "outputs/portfolio/final_report_holdings_table.md"), "utf8").split("\n")) {
  const c = line.trim().replace(/^\||\|$/g, "").split("|").map((s) => s.trim().replace(/\*\*/g, ""));
  if (c.length === 5 && (c[3].startsWith("$") || c[0] === "Total")) holdings.push(c);
}
const S = K.sleeves, R = K.risk, fan = K.fan, hb = K.holdback, cond = K.cond, ra = K.reserve_at;
const f33 = fan[fan.length - 1];
const region = Object.entries(K.region).sort((a, b) => b[1] - a[1]);
const nv = Object.values(K.nvda).reduce((a, b) => a + b, 0), tw = Object.values(K.taiwan).reduce((a, b) => a + b, 0);
const sim = K.sim, simFit = K.sim_sleeves;
const SIM = "Simulation results do not prove future outcomes.";
const GR = K.grades, AVG = (t) => GR[t].reduce((a, b) => a + b, 0) / 4;
const ORDER = ["ACGL", "CI", "DECK", "EG", "LDOS", "TMUS", "VICI", "CMCSA", "EXE", "FISV", "LULU", "O"];
const BOTH = new Set(["ACGL", "CI", "DECK", "EG", "LDOS", "TMUS", "VICI"]);
const GRADED = ORDER.filter((t) => AVG(t) >= 3), FAILED = ORDER.filter((t) => AVG(t) < 3);
const SP = K.split, NEW = SP.new, NEW5 = SP.new_both;  // Deckers is already held at its loss-budget maximum
const NAME = { NVDA: "Nvidia", "2454": "MediaTek", ADBE: "Adobe", WTKWY: "Wolters Kluwer", OTEX: "Open Text", TCOM: "Trip.com", EEFT: "Euronet", DECK: "Deckers", ADDYY: "adidas", SNY: "Sanofi" };
const FIN = [ // docs/finalists_2026-11-19.md (Round 2 method; insurers on residual income, REITs on FFO)
  ["Arch Capital (ACGL)", "Both", "1.15 / 1.37 / 1.32", "0.23 vs 0.34", "$14,301"],
  ["Cigna (CI)", "Both", "1.87 / 3.99 / 2.11", "0.33 vs 0.73", "$8,745"],
  ["Deckers (DECK), held", "Both", "1.54 / 1.46 / 1.60", "1.08 vs 1.22", "$8,471"],
  ["Everest (EG)", "Both", "1.14 / 1.35 / 1.28", "0.24 vs 0.77", "$14,214"],
  ["Leidos (LDOS)", "Both", "1.63 / 2.40 / 2.06", "0.59 vs 1.11", "$26,655"],
  ["T-Mobile (TMUS)", "Both", "1.81 / 3.17 / 2.46", "0.42 vs 0.97", "$19,169"],
  ["VICI Properties (VICI)", "Both", "1.43 / 1.92 / 1.58", "0.74 vs 1.06", "n/m"],
  ["Comcast (CMCSA)", "Ours", "3.54 / 4.37 / 3.68", "0.88 vs 0.97", "$8,624"],
  ["Expand Energy (EXE)", "Ours", "1.62 / 2.84 / 3.07", "0.37 vs 0.38", "n/m"],
  ["Fiserv (FISV)", "Ours", "4.19 / 4.67 / 4.50", "0.83 vs 1.08", "$8,915"],
  ["Lululemon (LULU)", "Ours", "1.50 / 1.66 / 1.19", "0.81 vs 1.22", "$7,206"],
  ["Realty Income (O)", "Ours", "1.34 / 1.81 / 2.14", "0.79 vs 1.01", "$51,750"],
];

// ---------- references ----------
function references() {
  const md = fs.readFileSync(path.join(ROOT, "docs/final_report_references_APA.md"), "utf8");
  const list = md.split("## Reference list (alphabetical)")[1].split("## Company sources")[0];
  const out = [];
  for (const raw of list.split("\n")) {
    const line = raw.trim();
    if (!line) continue;
    const m = line.match(/^(.*?)(\s\((?:CHECK|one entry|VXUS|the 4\.94%|inflation)[^]*\))$/);
    const runs = (m ? m[1] : line).split("*").map((s, i) => new TextRun({ text: s, italics: i % 2 === 1 }));
    if (m) runs.push(hl(m[2]));
    out.push(new Paragraph({ spacing: DOUBLE, indent: { left: 720, hanging: 720 }, children: runs }));
    if (line.startsWith("Anthropic.")) out.push(para([hl("[Required by the Wharton AI policy, inside the citation: add 1-2 sentences here, in your own words, on how the team used Claude]")], { indent: { left: 720 } }));
  }
  out.push(para([hl("[Add each company filing you cite and one entry per AI tool teammates used; delete entries you do not cite]")], { indent: { left: 720, hanging: 720 } }));
  return out;
}

const fan0 = fan[0], fan1 = fan[1];
const children = [
  // ---------- read-me page (delete before submitting) ----------
  para([hl("READ ME FIRST - DELETE THIS PAGE BEFORE SUBMITTING")], { alignment: AlignmentType.CENTER }),
  ...facts([
    "How to use: every yellow [Write: ...] line is a paragraph the team writes, with a word budget. The plain bullets under it are the facts for that paragraph: turn them into your own sentences, then delete the bullets and the yellow line. Tables, figures, captions, notes and references are ready.",
    "AI rule: work generated by AI may not be submitted as the team's own. The numbers, tables and charts come from our models (built with Claude's help); the sentences must be the team's. Cite AI use in APA (docs/final_report_references_APA.md).",
    "Wharton AI policy (submission page): AI may help generate ideas, but no AI-generated work may be submitted as the team's own; AI material that is included must be cited like any other reference, with 1-2 sentences on how the AI tool was used. So: write every sentence yourselves; keep the 'Produced with Claude' line in each figure and model-table note. The policy asks for the 1-2 sentences on how the AI tool was used 'in your citation': write them in the yellow slot after the Anthropic entry in References, and mention it in the reflection too.",
    "Final submission checklist -> where it is covered: required sections and page limits (this layout; check the page count at the end); final WInS portfolio with actual information (Table 1); how effectively the portfolio implemented the IPS (Section 2, third paragraph - required); Laura's goals (Section 3 throughout); reserve size and a responsible facility contribution (The Operating Reserve; A Responsible Facility Contribution); a credible co-sponsor range with confidence, uncertainty and language (The 2031 Range; Language for Co-Sponsors); evidence, assumptions and uncertainty (Tables 2-4, Figures, Assumptions section); IPS not revised, case cash flows at the start of each year, WInS gains kept out, permitted investments only, IPS and Trading Notes built on but not repeated (alignment notes below).",
    "Decisions still open: (1) 90% or 95% confidence; (2) the hold-back (0%, 10% or 20%); (3) the 2028 set: the 8 new names that pass the management grade, or only the 5 that also pass the alpha rule (Table 2 shows both); (4) the in-depth example: Wolters Kluwer or Deckers. Grade consistency to check: Comcast's missing company guidance was graded 3, Everest's 2 (Everest also missed analyst estimates); state the team rule for missing guidance in one line. The checklist asks for a contribution RANGE: present the minimum ('at least') together with an upper value (the median or the 90th percentile), as the facts below do.",
    "IPS alignment (the submitted IPS was not in the repo or Drive, so check these against it): (a) Table 1 is the IPS floor rule's target mix (both contributions in, m = 2) scaled to $300,000. The simulations give the same answer whether the 2027 money is held in that mix or under the year-by-year rule (Table 2, rows 1-2: 100% funded both ways), so the report does not need to say how the 2027 money is split; check your IPS wording. (a2) Under m = 2 only part of the $150,000 can go to stocks (about $108,000 on a typical path); the rest goes to the Treasury ladder: write 'the stock part of the 2028 contribution'. (a3) M12 was a research filter, not a pass mark: 4 of the 10 holdings were top two in their group, so do not write that every holding passed it. (a4) Wolters Kluwer and adidas are OTC ADRs bought inside WInS; the advisor asked Wharton about OTC ADRs on 17 Nov: if an answer came, follow it. (b) The beta-below-industry check, the alpha comparison, the country grades and the management grade were added after the freeze: present them as evaluation of the holdings and as extra risk checks inside the IPS's selection process for the 2028 contribution, never as a new strategy (the instructions forbid revising the IPS). (c) Headline results exclude the Great Depression (1940-2025); keep the with-Depression number (95.32%) visible as a sensitivity. (d) WInS gains or losses are not evidence: do not cite them. (e) Do not repeat the IPS or the Trading Notes; refer to them.",
    "Competition Guide: 'You may identify decisions you would make differently, but you may not redesign your strategy after observing the results.' So the weaknesses are answered here with evidence (Table 2), honest limitations, monitoring steps and the plan for the 2028 money, never with a new strategy.",
    "Page budget: 9-12 pages without references (title page included). The exhibits here take about 5 pages; the word budgets add up to about 1,650 words (about 6 double-spaced pages). If the finished report runs over 12 pages, drop Figure 5 (crash replays) or Figure 3 (reserve) and keep their facts in the text. More exhibits (risk shares, each stock vs its sector, the hold-back chart) are in outputs/final_report/ if you have room.",
  ], false),
  brk(),
  // ---------- title page ----------
  ...Array(3).fill(para([new TextRun("")])),
  para([hl("[Report title - the team's own]")], { alignment: AlignmentType.CENTER }),
  para([new TextRun("Wharton Global Youth Program Investment Competition 2026–27: Final Report")], { alignment: AlignmentType.CENTER }),
  para([new TextRun("")]),
  para([new TextRun("Team: "), hl("[team name]")], { alignment: AlignmentType.CENTER }),
  para([new TextRun("Members: "), hl("[member names]")], { alignment: AlignmentType.CENTER }),
  para([new TextRun("Advisor: "), hl("[advisor's first and last name]")], { alignment: AlignmentType.CENTER }),
  para([new TextRun("WInS username: "), hl("[username]")], { alignment: AlignmentType.CENTER }),
  para([new TextRun("December 4, 2026")], { alignment: AlignmentType.CENTER }),
  brk(),

  // ---------- Section 2 ----------
  h1("Portfolio Implementation"),
  write("Construction: how the IPS's floor rule set the mix (about 110 words)"),
  ...facts([
    "IPS rule (Option 3): stocks = 2 x cushion (wealth above the floor), the rest in Treasuries; the floor = what the 2033 reserve costs today at the 5.24% ladder yield.",
    `Table 1 is the rule's target mix for the start of 2028, after both contributions, scaled to the $300,000 account (structure model v4).`,
    `Treasury ladder ${$(S["Treasury ladder"])} (${pc(S["Treasury ladder"] / 300000)}, target 33.6%): five iBonds funds and five Treasury bonds, one per payment year 2033-2042, blended locked-in yield 5.24%.`,
    `Core ETFs ${$(S["Core ETFs"])} (${pc(S["Core ETFs"] / 300000)}, target 17.1%; target split VOO 70% / VXUS 30%, actual ${pc(K.amt.VOO / S["Core ETFs"], 0)} / ${pc(K.amt.VXUS / S["Core ETFs"], 0)}). Above target because the money left after the stock purchases went to VOO and VXUS on 6 Nov.`,
    `Sector tilts ${$(S["Sector tilts"])} (${pc(S["Sector tilts"] / 300000)}): XLI 3.0%, XLK 1.5%, XLV 2.5%, XLF 2.5%. Individual stocks ${$(S["Individual stocks"])} (${pc(S["Individual stocks"] / 300000)}, target 39.8%): ten companies. Cash ${$(S["Cash"])}.`,
  ]),
  ...table(1, "Holdings at the Original $300,000", ["Ticker", "Name of investment", "Asset type", "Amount", "%"],
    holdings, [2200, 3050, 1700, 1410, 1000],
    "Amounts at the prices paid in WInS (6 November 2026 positions), scaled to the original $300,000; cash is the remainder after purchases and commissions.", 3),
  ...figure("fig1_allocation.png", "The WInS Portfolio at the Original $300,000, by Sleeve",
    "Treasury ladder: five iBonds term funds and five Treasury bonds matched to the 2033-2042 payments. Data from Table 1."),
  write("Key holdings and how they were chosen (about 120 words)"),
  ...facts([
    `Process (IPS): the M12 company score ranked the candidates in each industry (a research filter, never a value or weight: ${K.tests.filter((x) => x[2] === "yes").length} of our 10 holdings were in their group's top two - ${K.tests.filter((x) => x[2] === "yes").map((x) => NAME[x[0]]).join(", ")}; Euronet was not scored) -> the binding tests were the Round 2 value tests: DCF value above price at beta 1.0, the 5-year beta and the full-history beta; bear-case upside/downside of at least 1.0; red flags (Piotroski, Beneish); size from a 2% worst-year loss budget -> 4 Nov macro and red-flag check. All ten holdings passed the value tests.`,
    `Three groups: AI beneficiaries (NVIDIA, MediaTek) ${$(K.ai["AI beneficiary"])}; AI adopters (Adobe, Wolters Kluwer, Open Text) ${$(K.ai["AI adopter"])}; non-AI (Trip.com, Euronet, Deckers, adidas, Sanofi) ${$(K.ai["Non-AI"])}.`,
    "One holding in depth, Wolters Kluwer: value 1.23 times the price at beta 1.0, 1.77 at its 5-year beta (0.59), 1.39 at its full-history beta; the check of 4 Nov removed a one-off EUR 232m disposal gain from operating income; bear case 0.84 -> upside +23% / downside -16% = 1.49; Piotroski 6/9, Beneish -2.71 (no flag); worst year 2008 -40.2% -> maximum position $14,924, held $14,801 (4.9%). Its M12 rank was 12 of 19: it was bought on the value tests, not the score.",
    "Alternative example that passes every test, Deckers: M12 1st of 13; value 1.54 / 1.46 / 1.60 times the price (beta 1.0, 5-year, full history); bear case still 1.11 times the price; Piotroski 5/9, Beneish -2.62 (no flag); worst year 1998 -70.8% -> maximum $8,471, held $8,473; passes our beta rule and the winner's alpha rule; management grade 3.50.",
  ]),
  write("How effectively the portfolio implemented the IPS: diversification, risk and the gaps (about 150 words; required by the checklist)"),
  ...facts([
    `Against the IPS targets: ladder on target (${pc(S["Treasury ladder"] / 300000)} vs 33.6%); core ETFs ${(100 * (S["Core ETFs"] / 300000 - 0.171)).toFixed(1)} points above (17.1% target); stocks ${(100 * (0.398 - S["Individual stocks"] / 300000)).toFixed(1)} points below (39.8% target) because the 2% loss budget and the number of names passing every test limited the stock buys, and the remainder went to the core funds on 6 Nov (confirm the reason); tilts on target (${pc(S["Sector tilts"] / 300000)} vs 9.5%).`,
    `Loss budget kept: ${K.tests.filter((x) => x[5] <= 0).length} of the 10 stock positions are inside their 2% worst-year maximum (for example Wolters Kluwer $14,801 held vs $14,924 allowed); Deckers is $2 over at the price paid ($8,473 vs $8,471).`,
    `Risk check (60 months): individual stocks are ${pc(R["Individual stocks"][0])} of the money but ${pc(R["Individual stocks"][1])} of the variance; the ladder ${pc(R["Treasury ladder"][0])} of the money and ${pc(R["Treasury ladder"][1])} of the variance. Against their global sector funds, ${K.stocks.filter((s) => +s[4] < +s[7]).length} of 10 stocks have a lower beta; not: ${K.stocks.filter((s) => +s[4] >= +s[7]).map((s) => NAME[s[0]]).join(', ')}.`,
    "Efficient-frontier diagnostic: our IPS target mix returned 6.7% at 13.2% volatility over 60 months, below the historical frontier, and the 'optimal' weights swing from 0% to 100% when the same months are resampled: evidence for sizing by the floor rule and loss budget rather than by an optimizer.",
    `26 holdings plus cash; Herfindahl index ${K.hhi.toFixed(3)}, so about ${K.n_eff.toFixed(1)} equally sized holdings; no stock above 5% (largest: Wolters Kluwer 4.9%); stocks from 7 countries.`,
    `By region (whole account): ${region.slice(0, 4).map(([k, v]) => `${k} ${pc(v / 300000)}`).join(", ")}.`,
    `Hidden overlaps: Nvidia ${pc(nv / 300000)} of the account counting VOO and XLK; Taiwan ${pc(tw / 300000)} counting VXUS.`,
    "Country grades (student judgment: World Bank governance, inflation, inequality, S&P rating): every country we hold grades A or B.",
  ]),

  // ---------- Section 3 ----------
  brk(),
  h1("Integrated Recommendation and Reflection"),
  write("Opening (about 30 words): what this section shows; every projection starts from Laura's $300,000 (2027) and $150,000 (2028), never from WInS gains or losses"),
  typeHere(),
  h2("Supporting the Ten-Year Commitment"),
  write("How the strategy protects the ten payments (about 150 words)"),
  ...facts([
    `The reserve needed at the start of 2033 is ${$(K.reserve)}: the cost of ten $50,000 payments at 5.24%. The floor rises from ${$(fan0.floor)} (2027) to that amount.`,
    "Breach point: with m = 2 the floor breaks only if stocks fall more than 47.4% in one year; the worst S&P 500 year since 1940 is -36.6% (2008).",
    `Monte Carlo (10,000 paths, 5-year blocks of S&P 500 years 1940-2025, average set to the M02 base case 6.95%): all ten payments funded in ${pc(K.funded_1940, 2)} of paths; median wealth at the start of 2033 ${$(f33.p50)} (10th percentile ${$(f33.p10)}).`,
    `Sensitivity: including the Great Depression years (1928-2025) gives ${pc(K.funded_1928, 2)}.`,
    `With our actual holdings instead of the index (Table 2): ${sim[2][1]} funded with today's holdings, ${sim[5][1]} once the 2028 additions are in. The result does not depend on how the 2027 money is split (Table 2, rows 1-2).`,
  ]),
  ...figure("fig2_wealth_floor.png", "Projected Wealth and the Floor, 2027-2033",
    `Laura's plan ($300,000 in 2027 and $150,000 in 2028); 10,000 simulated paths from 5-year blocks of S&P 500 returns for 1940-2025, the Great Depression excluded (Damodaran, 2019; YCharts, 2026), average set to 6.95%. ${SIM}`),
  ...table(2, "Laura's Plan Simulated With Our Actual Holdings",
    ["Run", "Payments funded", "At least (95%)", "At least (90%)", "Median leftover"],
    [["1. S&P 500 index as the stock sleeve (Figure 2)", sim[0][1], sim[0][3], sim[0][4], sim[0][5]],
     ["2. Index, Table 1 mix held through 2027", sim[1][1], sim[1][3], sim[1][4], sim[1][5]],
     ["3. Our holdings (Table 1 mix)", sim[2][1], sim[2][3], sim[2][4], sim[2][5]],
     [`4. Plus the 2028 additions (${NEW.length} new names that pass the management grade)`, sim[5][1], sim[5][3], sim[5][4], sim[5][5]],
     [`5. Plus only the ${NEW5.length} that also pass the alpha rule`, sim[6][1], sim[6][3], sim[6][4], sim[6][5]]],
    [3560, 1450, 1450, 1450, 1450],
    `Same market paths as Figure 2. Row 1 follows the floor rule from 2027 (the basis of Figure 2 and Table 4); rows 2-5 hold Table 1's mix through 2027 and follow the rule from 2028. Rows 3-5: each stock sleeve = Treasury-bill return + beta x (market - bill) + its own shock, with beta ${simFit[0][1]} and own volatility ${simFit[0][2]} for our holdings, and ${simFit[4][1]} and ${simFit[4][2]} once the new names take a third of the stock sleeve from 2028 in equal weights (beta ${simFit[5][1]} with only those that also pass the alpha rule); no past alpha assumed. Leftover = wealth in 2033 above the reserve. ${SIM}`),
  h2("The Operating Reserve"),
  write("The recommended reserve: its size, how it is formed in January 2033 and paid out (about 110 words)"),
  ...facts([
    `Recommended reserve size: ${$(K.reserve)} at the start of 2033, the cost of the ten $50,000 payments (the first is paid at once) at 5.24%; recalculate it at January 2033 yields: if the whole reserve had to be bought then, ${$(ra["0.0400"])} at 4.00% or ${$(ra["0.0300"])} at 3.00%.`,
    "Order (case): form the full reserve first; the first $50,000 is paid from it at once; then decide any facility contribution.",
    "The WInS ladder already matches each payment year: iBonds Dec 2032-2036 funds for 2033-2037; Treasury bonds maturing 2037-2041 for 2038-2042.",
    `Run-off at 5.24%: ${$(K.reserve)} before the 2033 payment, falling to $50,000 before the last payment in 2042 (Figure 3).`,
    "Yields: the WInS ladder is locked at 5.24%, and Laura's plan locks its bonds when it buys them in 2027-2028 (assumed at the same yield). Under the floor rule about half of the reserve ($204,000 on a typical path) is in Treasuries before 2033; the rest is bought in January 2033 by selling stocks, at that day's yields - one reason for the hold-back below.",
  ]),
  ...figure("fig5_reserve.png", "The Operating Reserve Paying Ten $50,000 Payments, 2033-2042",
    "Reserve of $401,623 at the start of 2033 earning the locked-in 5.24% ladder yield; each bar is the balance just before that year's payment."),
  h2("Investing the 2028 Contribution"),
  write("The plan for the 2028 contribution (about 130 words); the finalists are named here, not in Table 1"),
  ...facts([
    "Process for new money (the IPS's selection steps plus the added checks): S&P 500 companies -> country grade -> beta below the industry average -> M12 top three per industry -> Round 2 value tests -> the team's management grade.",
    "Result: 12 finalists, all on WInS and above $5 (contribution rule); 7 pass both our rule and the winner's (alpha above as well), 5 ours only (Table 3).",
    `How much goes to stocks: the IPS rule (stocks = 2 x cushion) puts about ${$(SP.stock_p50)} of the $150,000 into stocks on a typical path (${$(SP.stock_p10)} after a weak 2027, ${$(SP.stock_p90)} after a strong one); the rest, about ${$(150000 - SP.stock_p50)}, goes to the Treasury ladder. Write 'the stock part of the 2028 contribution', not the whole $150,000.`,
    `Management grades (the team's, 4 Dec; four items 1-5, pass = average of 3.0 or more, student judgment): ${GRADED.length} pass; fail: ${FAILED.map((t) => `${t} ${AVG(t).toFixed(2)}`).join(", ")}. Deckers passes but is already held at its loss-budget maximum, so the new stock money goes to the other ${NEW.length}: ${NEW.join(", ")}.`,
    "Grade flags to mention: Leidos controversies 2 (open DOJ criminal investigation into three federal procurements); T-Mobile governance 2 (Deutsche Telekom control); Comcast governance 2 (Class B voting control); Fiserv guidance record 1 (FY2025 guidance cut); Everest capital allocation and guidance 2.",
    `Adding the ${NEW.length} new names lowers the stock sleeve's beta from ${simFit[0][1]} to ${simFit[4][1]} and raises funding from ${sim[2][1]} to ${sim[5][1]} (Table 2).`,
    `Option (team decides): only the ${NEW5.length} that also pass the winner's alpha rule (${NEW5.join(', ')}): beta ${simFit[5][1]}, funding ${sim[6][1]}, at least ${sim[6][4]} (90%) against ${sim[5][4]} for all ${NEW.length}. The small gain comes from their lower beta; past alpha is not proof of skill, and the projections assume none.`,
    `Sizes follow the 2% worst-year loss budget, which is ${$(SP.budget_2pct)} at the plan's 2028 scale (Table 3 shows the maximums at the $300,000 scale: multiply by ${(SP.budget_2pct / 6000).toFixed(2)}). Equal positions would be about ${$(SP.each_new)} each in ${NEW.length} names; the budget caps Lululemon at about ${$(SP.cap.LULU)} and Cigna at about ${$(SP.cap.CI)}. Wharton's answer to our advisor's questions on extra investments is pending.`,
  ]),
  ...table(3, "Finalists for the 2028 Contribution", ["Company", "Rules passed", "Value / price (beta 1, 5-yr, full)", "Beta vs industry", "Max position", "Management grade"],
    FIN.map((r) => { const t = r[0].match(/\(([A-Z]+)\)/)[1]; return [...r, `${AVG(t).toFixed(2)} ${AVG(t) >= 3 ? "pass" : "fail"}`]; }), [2300, 1100, 2100, 1400, 1200, 1260],
    "Round 2 method at 30 October prices (insurers on residual income, REITs on funds from operations). Max position = $6,000 / worst calendar-year loss (2% rule at the $300,000 scale; at the plan's 2028 scale multiply by about 1.58); n/m = not meaningful (no large losing year). Deckers is already held at its maximum. 'Both' = our beta rule and the 2023 winner's alpha-and-beta rule. Management grade = the team's average of capital allocation, guidance record, governance and controversies (1-5, 4 December 2026); pass = 3.0 or more (student judgment).", 2),
  h2("A Responsible Facility Contribution"),
  write("The recommended facility contribution: how much to contribute in 2033 and what is held back (about 140 words)"),
  ...facts([
    `What is left in 2033 after forming the ${$(K.reserve)} reserve, which already includes the first $50,000 payment (no hold-back): median ${$(hb["0%"]["50"])}; at least ${$(hb["0%"]["10"])} in 9 of 10 paths; at least ${$(hb["0%"]["5"])} in 19 of 20.`,
    "Hold-back = the share of that leftover the team keeps invested for Laura instead of contributing; it never comes out of the reserve and is not lost.",
    `Why: the part of the reserve not yet in Treasuries is bought in January 2033. If yields then are below 5.24% it costs more: at most ${$(ra["0.0400"] - ra["0.0524"])} more at 4.00% and ${$(ra["0.0300"] - ra["0.0524"])} at 3.00% (the cost if the whole reserve were bought then; about half is already in Treasuries on a typical path). A 10% hold-back keeps about ${$(hb["0%"]["50"] * 0.1)} on a median path.`,
    "Also covers what the model leaves out: our holdings' own swings (Table 2), trading costs, a facility cost overrun, a change in Laura's plans.",
  ]),
  ...table(4, "The 2033 Contribution at Each Hold-Back", ["Hold-back", "At least (95%)", "At least (90%)", "Median", "Kept back (median path)"],
    ["0%", "10%", "20%"].map((k) => [k, $(hb[k]["5"]), $(hb[k]["10"]), $(hb[k]["50"]), $(hb["0%"]["50"] - hb[k]["50"])]),
    [1800, 1890, 1890, 1890, 1890], `S&P 500 index as the stock sleeve (Table 2, row 1), 1940-2025 history; all ten payments funded in every row. ${SIM}`),
  h2("The 2031 Range and Our Confidence"),
  write("The co-sponsor range for 2031: its minimum, its upper end, the confidence level and the uncertainty (about 140 words)"),
  ...facts([
    "Form: the minimum ('at least') at the chosen confidence, with the median or the 90th percentile as the upper end so co-sponsors see a range. 90% = the 10th percentile (9 in 10 paths give at least this); 95% = the 5th percentile (19 in 20). [Team: choose one]",
    ...cond.map((c, i) => `${["Weak", "Typical", "Strong"][i]} markets to 2031 (balance ${$(c.balance)}): at least ${$(c.q["10"])} (90%) or ${$(c.q["5"])} (95%); median ${$(c.q["50"])}; 90th percentile ${$(c.q["90"])}. A hold-back scales these down (10% -> 90% of each).`),
    "In 2031 the team reports the line that matches Laura's actual balance; until then, the minimum depends on markets.",
    `Basis: these use the index as the stock sleeve. With our holdings the minimum seen from today is ${sim[2][4]} (90%) against ${sim[0][4]} for the index, and ${sim[5][4]} once the 2028 additions are in (Table 2): quote one basis and name it.`,
    "What could move it: the market path to 2031; a crash just before 2033 (Figure 5); bond yields when the reserve is formed.",
  ]),
  ...figure("fig4_range_2031.png", "The Minimum 2033 Contribution as It Would Look From the Start of 2031",
    `From three possible 2031 balances (weak, typical and strong markets to 2031), no hold-back; line 10th to 90th percentile, dot the median, black tick the 5th percentile; the labels give the minimum at 90% and 95% confidence; 1940-2025 history. ${SIM}`),
  h2("Language for Co-Sponsors"),
  write("Language Laura could use with co-sponsors (about 100 words) - the team writes it"),
  ...facts([
    "Must contain: the reserve and all ten payments come first; the minimum contribution at the chosen confidence; that it is a minimum, not a promise of the median; what could change it; when it becomes firm (the 2031 update, then January 2033); the hold-back.",
  ]),
  h2("Assumptions, Uncertainties and Limitations"),
  write("What the projections assume and where they could be wrong (about 140 words)"),
  ...facts([
    "Returns: M02 base case 6.95% a year for stocks as a simple average (range 5.64-7.48%), about 5.5% compound; S&P 500 history 1940-2025 (Damodaran 1928-2018, S&P via YCharts after 2018).",
    "Bonds: 5.24% locked for the WInS ladder; Laura's plan assumed to get the same yields in 2027-2028.",
    "Case cash flows at the start of each year: $300,000 in 2027, $150,000 in 2028, ten nominal $50,000 payments 2033-2042 (inflation does not change the dollars owed).",
    "Only permitted investments: stocks priced at $5 or more, ETFs and Treasuries available on WInS, in the portfolio and in every recommendation.",
    "Model limits: yearly rebalancing; one market index drives the stock sleeve; Table 2 uses betas from five years that include the 2022 fall and the AI rally.",
    `Small reward for stock risk on our own assumptions: M02 expects stocks to earn 5.5% a year (geometric) against the 5.24% ladder, about 0.26 points more. All $450,000 in Treasuries at 5.24% would leave ${$(K.all_treasury_left)} in 2033 almost for certain; the floor rule's median is ${$(hb["0%"]["50"])} and its mean ${$(K.mean_left)}, with half of the paths below the all-Treasury result. Why the IPS still holds stocks: the chance of a much larger contribution (90th percentile ${$(hb["0%"]["90"])}) while the floor protects the payments.`,
    "Path dependence: the floor rule sells stocks after falls; after a deep fall the stock share can stay near zero for the rest of the period (the 'cash lock').",
    "No stock-picking skill is assumed (zero alpha): the plan's safety does not depend on our picks, and the 2% loss budget caps any one mistake.",
    "Not modelled: taxes (the case does not say whether Laura's money is taxable, so we do not assume it); fund fees beyond the core fund's 0.03%, which is inside the return assumption (iBonds about 0.07%, the sector funds and VXUS: check the fact sheets); trading costs of the OTC ADRs (Wolters Kluwer, adidas) and of MediaTek's Taiwan listing.",
    "Stress tests (Figure 5): the dot-com bust placed in 2030-2032 still funds every payment but cuts the 2033 leftover by 77%; 2008 in 2032 by 80%; only a -50% year in 2032 leaves the payments short ($16,053).",
  ]),
  ...figure("fig8_replays.png", "Crash Replays: Historical Crashes Placed Just Before 2033",
    "Deterministic stress tests: the actual crash years replace 2030-2032; all other years earn 5.5%. The reverse stress (-50% in 2032) is the only case that leaves the payments short."),
  h2("What to Monitor as 2031 and 2033 Approach"),
  write("A short monitoring plan (about 80 words); any limits are the team's student judgments"),
  ...facts([
    "Each January: wealth against the floor (the cushion); bond yields when the 2028 money is invested and when the reserve is formed.",
    "Each stock: red flags (Piotroski, Beneish), the value tests, and its worst-year loss against the 2% budget. For the 2028 names, the issues behind their weakest grades: the Leidos DOJ investigation, control at T-Mobile, and capital allocation everywhere.",
    `Overlaps: Nvidia (${pc(nv / 300000)}) and Taiwan (${pc(tw / 300000)}) across sleeves.`,
    "The ladder: replace a maturing holding only with one for the same payment year.",
    "Buy the plan's Treasury ladder as each contribution arrives (2027, 2028), so the 5.24% assumption is locked for Laura's real money as it already is in WInS; re-measure yields when the reserve is formed in January 2033.",
  ]),
  h2("Team Reflection"),
  write("Research, collaboration, disagreements, decisions and learning (about 170 words) - entirely the team's words"),
  ...facts([
    "Prompts: how the research rounds worked (M12, Round 2, wave 3, the universe screen) and who did what; one disagreement and how it was settled (for example: counting the Great Depression or not; dropping Fox; keeping Nvidia although its beta is above its industry's); a decision you would make differently; what you learned about valuation, risk and the client.",
    "What you would do differently (the Competition Guide allows this, without redesigning the strategy): for example, applying the beta check before the 6 Nov purchases, or testing stock-picking against a simple index-plus-ladder plan earlier.",
    "Generative AI use, in your words: what Claude did (model code, data gathering, charts and tables, fact checks, and pulling the filings the graders used, as each grading sheet records) and what the team did (all decisions, the grades and their reasons, and the text). Cite it (Anthropic, 2026).",
  ]),

  // ---------- references ----------
  brk(),
  h1("References"),
  ...references(),
];

const doc = new Document({
  creator: "Team", title: "Final Report draft",
  numbering: { config: [{ reference: "facts", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 360, hanging: 240 } } } }] }] },
  styles: {
    default: { document: { run: { font: FONT, size: 24 }, paragraph: { spacing: DOUBLE } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 24, bold: true, color: "000000" },
        paragraph: { alignment: AlignmentType.CENTER, spacing: DOUBLE, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 24, bold: true, color: "000000" },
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
  const out = path.join(OUT, "Final_Report_DRAFT.docx");
  fs.writeFileSync(out, buf);
  console.log("wrote", out);
});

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
    children: [new Paragraph({ spacing: SINGLE, keepNext: rows.length <= 14, alignment: i >= rightFrom ? AlignmentType.RIGHT : AlignmentType.LEFT,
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
const VM = K.volmodels["1940"].results;
const VH = K.volholdings, BS = "Block bootstrap (M07, every path)", GA = "GJR-GARCH(1,1), Student-t", RG = "Two regimes (calm / turbulent)";
const FIVE = Object.keys(VH.rows).find((k) => k.startsWith("Plus"));
const CV = K.cover, Y4 = CV.yields["0.0400"], Y3 = CV.yields["0.0300"];
const region = Object.entries(K.region).sort((a, b) => b[1] - a[1]);
const nv = Object.values(K.nvda).reduce((a, b) => a + b, 0), tw = Object.values(K.taiwan).reduce((a, b) => a + b, 0);
const sim = K.sim, simFit = K.sim_sleeves;
const SIM = "Simulation results do not prove future outcomes.";
const GR = K.grades, AVG = (t) => GR[t].reduce((a, b) => a + b, 0) / 4;
const ORDER = ["ACGL", "CI", "DECK", "EG", "LDOS", "TMUS", "VICI", "CMCSA", "EXE", "FISV", "LULU", "O"];
const BOTH = new Set(["ACGL", "CI", "DECK", "EG", "LDOS", "TMUS", "VICI"]);
const GRADED = ORDER.filter((t) => AVG(t) >= 3), FAILED = ORDER.filter((t) => AVG(t) < 3);
const CO = { ACGL: "Arch Capital", CI: "Cigna", LDOS: "Leidos", TMUS: "T-Mobile", VICI: "VICI Properties" };
const RANK = { Selected: 0, "Already held": 1, "No: alpha rule": 2, "No: grade": 3 };
const PLAN = (t) => (K.split.new_both.includes(t) ? "Selected" : t === "DECK" ? "Already held" : AVG(t) < 3 ? "No: grade" : "No: alpha rule");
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
    "Decisions made (Pat, 4 Dec): headline history 1940-2025; the co-sponsor range is given by 2031 market case (weak, typical, strong) with a minimum at 95% confidence, the median and an upper end (Table 5); the stock part of the 2028 contribution goes to the 5 finalists that pass both rules, the value tests and the management grade (ACGL, CI, LDOS, TMUS, VICI; text only, not Table 1); OTC ADRs are allowed. Still open: (1) the hold-back: 0%, 10% or 20% (Table 4 shows what each covers: 10% covers a fall in bond yields to 4.00% in about 19 of 20 paths, 20% a fall to 3.00%); (2) the in-depth example: Wolters Kluwer or Deckers.",
    `Careful with '$50,000 at 95%': seen from today the 95% minimum is ${$(hb["0%"]["5"])}; $50,000 or more comes in ${pc(K.p50k, 1)} of paths (about 9 in 10). '$50,000 with 95% confidence' is true from 2031 if the balance is then at least ${$(K.bal50k)}, which ${pc(K.bal50k_share, 0)} of paths reach (the typical case included: Table 5). Quote Table 5's numbers, or say 'about 9 in 10' for $50,000.`,
    `Company guidance found for the three 'no guidance' grades (from call transcripts and summaries: check the companies' own releases before citing). Arch gives yearly ranges, not EPS: 2025 catastrophe load 7-8% of earned premium and tax rate 16-18%; the 2025 tax rate came in at 14.9%, better than guided. Everest missed its 2024-2026 targets (return above 17%, combined ratio 89-91%; the 2024 combined ratio was 102.3%), then set 'mid-teens return over the cycle' and stopped detailed guidance (2025: 13.1%). Comcast gives directional statements only (Peacock losses to improve in 2026; buybacks paused until the mid-2027 separation). Arch passes at any guidance grade; Everest and Comcast each pass only with a 4, so the pass list is unchanged unless a grader raises one. Only Everest would then join the 2028 names (Comcast does not pass the alpha rule), and the rerun with Everest added barely moves the plan (${K.sens[0][2]} funded against ${sim[6][1]}).`,
    `IPS alignment (checked against the IPS text, 4 Dec): (a) The IPS states a 1:2 ratio of bonds to stocks once the 2028 contribution is in: Table 1 holds ${pc(K.bonds_share)} in the ladder and cash and ${pc(1 - K.bonds_share)} in stocks and funds, so it is met. The sleeve targets (17.1% / 9.5% / 39.8%) are our trade plan from the Trading Notes, not IPS numbers: call them 'our plan's targets'. The simulations give the same answer whether the 2027 money is held in Table 1's mix or under the year-by-year rule (Table 2, rows 1-2), so the report does not need to say how the 2027 money is split. (a2) Under m = 2 only part of the $150,000 can go to stocks (about ${$(SP.stock_p50)} on a typical path); the rest goes to the Treasury ladder: write 'the stock part of the 2028 contribution'. (a3) The IPS names valuation discipline (value above price, bear cases, stress tests) and the 2% worst-year rule for each stock and sector fund. It does not name M12, so mention M12 only as a research step (4 of the 10 holdings were top two in their group). (a4) The IPS quotes 2008 as a 38% fall: that is the index without dividends (-38.5%); our data include dividends (-36.6%). Use either and say which. (a5) IPS phrases the report can build on: 'partially funding the payments beforehand' (about half of the reserve is in Treasuries before 2033); 'part of what is left at the start of 2033 would go towards the facility contribution' (the hold-back); 'a range based on good and bad market cases' (Table 5). (b) The beta-below-industry check, the alpha comparison, the country grades and the management grade were added after the freeze: present them as evaluation of the holdings and as extra risk checks inside the IPS's valuation discipline for the 2028 contribution, never as a new strategy (the instructions forbid revising the IPS). (c) Headline results exclude the Great Depression (1940-2025); keep the with-Depression number (${pc(K.funded_1928, 2)}) visible as a sensitivity. (d) WInS gains or losses are not evidence: do not cite them. (e) Do not repeat the IPS or the Trading Notes; refer to them.`,
    "Competition Guide: 'You may identify decisions you would make differently, but you may not redesign your strategy after observing the results.' So the weaknesses are answered here with evidence (Table 2), honest limitations, monitoring steps and the plan for the 2028 money, never with a new strategy.",
    "Page budget: 9-12 pages without references (title page included). The exhibits here take about 5 pages; the word budgets add up to about 1,650 words (about 6 double-spaced pages). If the finished report runs over 12 pages, drop Figure 5 (crash replays) or Figure 3 (reserve) and keep their facts in the text. Table 5 and Figure 4 show the same numbers: keep one if space is short. More exhibits (risk shares, each stock vs its sector, the hold-back chart) are in outputs/final_report/ if you have room.",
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
    "IPS rule: stocks = 2 x cushion (wealth above the floor), the rest in Treasuries; the floor = what the ten payments cost today in Treasuries (at the 5.24% ladder yield).",
    `Table 1 is the rule's target mix for the start of 2028, after both contributions, scaled to the $300,000 account. It meets the IPS's 1:2 ratio of bonds to stocks: ${pc(K.bonds_share)} in the ladder and cash, ${pc(1 - K.bonds_share)} in stocks and funds.`,
    `Treasury ladder ${$(S["Treasury ladder"])} (${pc(S["Treasury ladder"] / 300000)}, our plan's target 33.6%): five iBonds funds and five Treasury bonds, one per payment year 2033-2042, blended locked-in yield 5.24%.`,
    `Core ETFs ${$(S["Core ETFs"])} (${pc(S["Core ETFs"] / 300000)}, target 17.1%; target split VOO 70% / VXUS 30%, actual ${pc(K.amt.VOO / S["Core ETFs"], 0)} / ${pc(K.amt.VXUS / S["Core ETFs"], 0)}). Above our plan's target because the money reserved for Samsung, whose order WInS could not fill (see the third paragraph), went to VOO (+11 shares) and VXUS (+95 shares) on 6 Nov.`,
    `Sector tilts ${$(S["Sector tilts"])} (${pc(S["Sector tilts"] / 300000)}): XLI 3.0%, XLK 1.5%, XLV 2.5%, XLF 2.5%. Individual stocks ${$(S["Individual stocks"])} (${pc(S["Individual stocks"] / 300000)}, our plan's target 39.8%): ten companies. Cash ${$(S["Cash"])}.`,
  ]),
  ...table(1, "Holdings at the Original $300,000", ["Ticker", "Name of investment", "Asset type", "Amount", "%"],
    holdings, [2200, 3050, 1700, 1410, 1000],
    "Amounts at the prices paid in WInS (6 November 2026 positions), scaled to the original $300,000; cash is the remainder after purchases and commissions.", 3),
  ...figure("fig1_allocation.png", "The WInS Portfolio at the Original $300,000, by Sleeve",
    "Treasury ladder: five iBonds term funds and five Treasury bonds matched to the 2033-2042 payments. Data from Table 1."),
  write("Key holdings and how they were chosen (about 120 words)"),
  ...facts([
    `Process: the M12 company score ranked the candidates in each industry (a research filter, never a value or weight; the IPS does not name it: ${K.tests.filter((x) => x[2] === "yes").length} of our 10 holdings were in their group's top two - ${K.tests.filter((x) => x[2] === "yes").map((x) => NAME[x[0]]).join(", ")}; Euronet was not scored) -> the binding tests were the IPS's valuation discipline (our Round 2 value tests): DCF value above price at beta 1.0, the 5-year beta and the full-history beta; bear-case upside/downside of at least 1.0; red flags (Piotroski, Beneish); size from the IPS's 2% worst-year loss rule -> 4 Nov macro and red-flag check. All ten holdings passed the value tests.`,
    `Three groups: AI beneficiaries (NVIDIA, MediaTek) ${$(K.ai["AI beneficiary"])}; AI adopters (Adobe, Wolters Kluwer, Open Text) ${$(K.ai["AI adopter"])}; non-AI (Trip.com, Euronet, Deckers, adidas, Sanofi) ${$(K.ai["Non-AI"])}.`,
    "One holding in depth, Wolters Kluwer: value 1.23 times the price at beta 1.0, 1.77 at its 5-year beta (0.59), 1.39 at its full-history beta; the check of 4 Nov removed a one-off EUR 232m disposal gain from operating income; bear case 0.84 -> upside +23% / downside -16% = 1.49; Piotroski 6/9, Beneish -2.71 (no flag); worst year 2008 -40.2% -> maximum position $14,924, held $14,801 (4.9%). Its M12 rank was 12 of 19: it was bought on the value tests, not the score.",
    "Alternative example that passes every test, Deckers: M12 1st of 13; value 1.54 / 1.46 / 1.60 times the price (beta 1.0, 5-year, full history); bear case still 1.11 times the price; Piotroski 5/9, Beneish -2.62 (no flag); worst year 1998 -70.8% -> maximum $8,471, held $8,473; passes our beta rule and the winner's alpha rule; management grade 3.50.",
  ]),
  write("How effectively the portfolio implemented the IPS: diversification, risk and the gaps (about 150 words; required by the checklist)"),
  ...facts([
    `Against our plan's targets: ladder on target (${pc(S["Treasury ladder"] / 300000)} vs 33.6%); core ETFs ${(100 * (S["Core ETFs"] / 300000 - 0.171)).toFixed(1)} points above (17.1%); stocks ${(100 * (0.398 - S["Individual stocks"] / 300000)).toFixed(1)} points below (39.8%); tilts on target (${pc(S["Sector tilts"] / 300000)} vs 9.5%). The IPS's own 1:2 ratio of bonds to stocks is met (${pc(K.bonds_share)} vs ${pc(1 - K.bonds_share)}).`,
    "Why the stocks are below the plan (trade record, 5-6 Nov): (1) Samsung, planned at up to $14,664, could not be bought: the WInS price for Korea did not update during the session (it showed the previous close) and the order did not fill, so that money went to VOO and VXUS; (2) prices had risen above the 3 Nov closes, so share counts were cut to keep each position inside its loss maximum. WInS also did not execute the Amsterdam and Frankfurt (Xetra) orders, so Wolters Kluwer and adidas are held as US over-the-counter ADRs, which are allowed.",
    `Loss budget kept: ${K.tests.filter((x) => x[5] <= 0).length} of the 10 stock positions are inside their 2% worst-year maximum (for example Wolters Kluwer $14,801 held vs $14,924 allowed); Deckers is $2 over at the price paid ($8,473 vs $8,471). The four sector funds are inside the rule too: a repeat of each fund's worst year costs 0.6-1.4% of the account (XLF 1.37%, XLI 1.16%, XLK 0.63%, XLV 0.58%).`,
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
    "Breach point: with m = 2 the floor breaks only if stocks fall more than 47.4% in one year; the worst S&P 500 year since 1940 is -36.6% with dividends (2008; the IPS's 38% is the index without dividends, -38.5%).",
    `Simulation (block bootstrap: every one of the ${K.n_paths.toLocaleString("en-US")} equally likely six-year paths built from 5-year blocks of S&P 500 years 1940-2025, average set to the M02 base case 6.95%): all ten payments funded in ${pc(K.funded_1940, 2)} of paths; median wealth at the start of 2033 ${$(f33.p50)} (10th percentile ${$(f33.p10)}).`,
    `Sensitivity: including the Great Depression years (1928-2025, ${K.n_paths_1928.toLocaleString("en-US")} paths) gives ${pc(K.funded_1928, 2)}. Every unfunded path contains 1931: -43.8% in the data, -48.8% once the whole history is shifted down to our base-case average, which is past the -47.4% breach point. At the historical average every path is funded.`,
    `Method check (volatility models, m07/vol.py): the bootstrap can only replay years that happened, and no year of 1940-2025 is bad enough to break the floor. Two standard models in which volatility comes in clusters and worse years than any in the sample can occur - a GARCH model (Bollerslev, 1986; Glosten et al., 1993) and a two-regime model (Hamilton, 1989), fitted to monthly S&P 500 data for 1940-2025 and given the same average and the same yearly volatility - fund all ten payments in ${pc(VM["GJR-GARCH(1,1), Student-t"].funded, 2)} and ${pc(VM["Two regimes (calm / turbulent)"].funded, 2)} of 200,000 paths. Their 95% minimums (${$(VM["GJR-GARCH(1,1), Student-t"].q5)} and ${$(VM["Two regimes (calm / turbulent)"].q5)}) and medians (${$(VM["GJR-GARCH(1,1), Student-t"].q50)} and ${$(VM["Two regimes (calm / turbulent)"].q50)}) are close to the bootstrap's (${$(hb["0%"]["5"])} and ${$(hb["0%"]["50"])}). Fair wording: payments funded in about 99.5% to 100% of paths depending on the method; the range does not depend on the method.`,
    `The same two models with our actual holdings (the market follows each model; our holdings follow the market with their measured beta and own swings, as in Table 2): today's holdings fund ${pc(VH.rows["Our holdings today"][GA].funded, 2)} (GARCH) and ${pc(VH.rows["Our holdings today"][RG].funded, 2)} (two regimes) against ${sim[2][1]} in Table 2; with the five 2028 names ${pc(VH.rows[FIVE][GA].funded, 2)} and ${pc(VH.rows[FIVE][RG].funded, 2)} against ${sim[6][1]}, with 95% minimums of ${$(VH.rows[FIVE][GA].q5)} and ${$(VH.rows[FIVE][RG].q5)} against ${sim[6][3]}. Harder case to state as a limitation: measured over 15 years (Feb 2011-Oct 2026) instead of 60 months, our holdings' own swings were ${pc(VH.sigma_A15)} a year, not ${pc(VH.sigma_A)}; then today's holdings fund ${pc(VH.measured_15_years["Our holdings today"][BS].funded, 2)} to ${pc(VH.measured_15_years["Our holdings today"][GA].funded, 2)} and with the five names ${pc(VH.measured_15_years[FIVE][BS].funded, 2)} to ${pc(VH.measured_15_years[FIVE][GA].funded, 2)} (that window applies today's weights backwards, so it is a harder case, not a better estimate).`,
    `With our actual holdings instead of the index (Table 2): ${sim[2][1]} funded with today's holdings, ${sim[6][1]} once the 2028 additions are in. The result does not depend on how the 2027 money is split (Table 2, rows 1-2).`,
  ]),
  ...figure("fig2_wealth_floor.png", "Projected Wealth and the Floor, 2027-2033",
    `Laura's plan ($300,000 in 2027 and $150,000 in 2028); every one of the ${K.n_paths.toLocaleString("en-US")} equally likely six-year paths built from 5-year blocks (Politis & Romano, 1992) of S&P 500 returns for 1940-2025, the Great Depression excluded (Damodaran, 2019; YCharts, 2026), average set to 6.95%. ${SIM}`),
  ...table(2, "Laura's Plan Simulated With Our Actual Holdings",
    ["Run", "Payments funded", "At least (95%)", "At least (90%)", "Median leftover"],
    [["1. S&P 500 index as the stock sleeve (Figure 2)", sim[0][1], sim[0][3], sim[0][4], sim[0][5]],
     ["2. Index, Table 1 mix held through 2027", sim[1][1], sim[1][3], sim[1][4], sim[1][5]],
     ["3. Our holdings (Table 1 mix)", sim[2][1], sim[2][3], sim[2][4], sim[2][5]],
     [`4. Plus the 2028 additions: the ${NEW5.length} finalists that pass both rules and the management grade`, sim[6][1], sim[6][3], sim[6][4], sim[6][5]],
     [`5. For comparison: all ${NEW.length} new names that pass the management grade`, sim[5][1], sim[5][3], sim[5][4], sim[5][5]]],
    [3560, 1450, 1450, 1450, 1450],
    `Same market paths as Figure 2; rows 3-5 add four random draws of each sleeve's own shocks per path (${(4 * K.n_paths).toLocaleString("en-US")} scenarios). Row 1 follows the floor rule from 2027 (the basis of Figure 2 and Table 4); rows 2-5 hold Table 1's mix through 2027 and follow the rule from 2028. Rows 3-5: each stock sleeve = Treasury-bill return + beta x (market - bill) + its own shock, with beta ${simFit[0][1]} and own volatility ${simFit[0][2]} for our holdings, and ${simFit[5][1]} and ${simFit[5][2]} once the five new names take a third of the stock sleeve from 2028 in equal weights (beta ${simFit[4][1]} with all eight graded names); no past alpha assumed. Leftover = wealth in 2033 above the reserve. ${SIM}${AI_CREDIT}`),
  h2("The Operating Reserve"),
  write("The recommended reserve: its size, how it is formed in January 2033 and paid out (about 110 words)"),
  ...facts([
    `Recommended reserve size: ${$(K.reserve)} at the start of 2033, the cost of the ten $50,000 payments (the first is paid at once) at 5.24%; recalculate it at January 2033 yields: if the whole reserve had to be bought then, ${$(ra["0.0400"])} at 4.00% or ${$(ra["0.0300"])} at 3.00%.`,
    "Order (case): form the full reserve first; the first $50,000 is paid from it at once; then decide any facility contribution.",
    "The WInS ladder already matches each payment year: iBonds Dec 2032-2036 funds for 2033-2037; Treasury bonds maturing 2037-2041 for 2038-2042.",
    `Run-off at 5.24%: ${$(K.reserve)} before the 2033 payment, falling to $50,000 before the last payment in 2042 (Figure 3).`,
    "Yields: the WInS ladder is locked at 5.24%, and Laura's plan locks its bonds when it buys them in 2027-2028 (assumed at the same yield). Under the floor rule about half of the reserve ($204,000 on a typical path) is in Treasuries before 2033; the rest is formed in January 2033 from the growth part of the portfolio, at that day's yields - one reason for the hold-back below. The IPS describes this as 'partially funding the payments beforehand', with the reserve 'formed on top of the previous bonds'.",
  ]),
  ...figure("fig5_reserve.png", "The Operating Reserve Paying Ten $50,000 Payments, 2033-2042",
    "Reserve of $401,623 at the start of 2033 earning the locked-in 5.24% ladder yield; each bar is the balance just before that year's payment."),
  h2("Investing the 2028 Contribution"),
  write("The plan for the 2028 contribution (about 130 words); the finalists are named here, not in Table 1"),
  ...facts([
    "Process for new money (the IPS's valuation discipline plus the added checks): S&P 500 companies -> country grade -> beta below the industry average -> M12 top three per industry -> Round 2 value tests -> the team's management grade.",
    "Result: 12 finalists, all on WInS and above $5 (contribution rule); 7 pass both our rule and the winner's (alpha above as well), 5 ours only (Table 3).",
    `How much goes to stocks: the IPS rule (stocks = 2 x cushion) puts about ${$(SP.stock_p50)} of the $150,000 into stocks on a typical path (${$(SP.stock_p10)} after a weak 2027, ${$(SP.stock_p90)} after a strong one); the rest, about ${$(150000 - SP.stock_p50)}, goes to the Treasury ladder. Write 'the stock part of the 2028 contribution', not the whole $150,000.`,
    `Management grades (the team's, 4 Dec; four items 1-5, pass = average of 3.0 or more, student judgment): ${GRADED.length} pass; fail: ${FAILED.map((t) => `${t} ${AVG(t).toFixed(2)}`).join(", ")}.`,
    `Decision (Pat, 4 Dec): the stock part of the 2028 contribution goes to the ${NEW5.length} names that pass every check (our beta rule, the winner's alpha rule, the value tests and the management grade): ${NEW5.map((t) => `${CO[t]} (${t})`).join(", ")}. Deckers passes every check too but is already held at its loss maximum. Not bought: ${NEW.filter((t) => !NEW5.includes(t)).join(", ")} (pass the grade, not the alpha rule); Everest (both rules, fails the grade); Comcast and Fiserv (fail the grade).`,
    "Grade flags among the five: Leidos controversies 2 (open DOJ criminal investigation into three federal procurements); T-Mobile governance 2 (Deutsche Telekom control).",
    `Effect (Table 2): adding the five lowers the stock sleeve's beta from ${simFit[0][1]} to ${simFit[5][1]} and raises funding from ${sim[2][1]} to ${sim[6][1]}; the 95% minimum rises from ${sim[2][3]} to ${sim[6][3]}. All ${NEW.length} graded names would give ${sim[5][1]} and ${sim[5][3]}. The gain comes from the lower beta; past alpha is not proof of skill, and the projections assume none.`,
    `Sizes on a typical path (equal positions, each at or below its 2% worst-year maximum; the budget is ${$(SP.budget_2pct)} at the plan's 2028 scale, and Table 3 shows the maximums at the $300,000 scale: multiply by ${(SP.budget_2pct / 6000).toFixed(2)}): ${Object.entries(SP.sized.sizes).map(([t, v]) => `${CO[t]} ${$(v)}`).join(", ")}. Cigna and Arch are at their maximums; no position is above ${pc(Math.max(...Object.values(SP.sized.sizes)) / SP.wealth_2028_median)} of the plan's value. With these sizes instead of equal weights the simulation gives ${pc(SP.sized.funded, 2)} funded. Actual sizes are set in 2028 from the balance then.`,
  ]),
  ...table(3, "Finalists for the 2028 Contribution", ["Company", "Rules", "Value / price (beta 1, 5-yr, full)", "Beta vs industry", "Max position", "Grade", "2028 plan"],
    FIN.map((r) => { const t = r[0].match(/\(([A-Z]+)\)/)[1]; return [...r, `${AVG(t).toFixed(2)} ${AVG(t) >= 3 ? "pass" : "fail"}`, PLAN(t)]; })
      .sort((a, b) => RANK[a[6]] - RANK[b[6]]), [2150, 800, 1850, 1250, 1050, 1060, 1200],
    `Round 2 method at 30 October prices (insurers on residual income, REITs on funds from operations). Rules: 'Both' = our beta rule and the 2023 winner's alpha-and-beta rule; 'Ours' = our beta rule only. Max position = $6,000 / worst calendar-year loss (2% rule at the $300,000 scale; at the plan's 2028 scale multiply by about ${(SP.budget_2pct / 6000).toFixed(2)}); n/m = not meaningful (no large losing year). Grade = the team's management grade: the average of capital allocation, guidance record, governance and controversies (1-5, 4 December 2026); pass = 3.0 or more (student judgment). 2028 plan: the stock part of the 2028 contribution goes to the names that pass both rules, the value tests and the management grade. Valuation and beta columns produced with Claude (Anthropic, 2026) from the team's models; the grades are the team's own.`, 2),
  h2("A Responsible Facility Contribution"),
  write("The recommended facility contribution: how much to contribute in 2033 and what is held back (about 140 words)"),
  ...facts([
    `What is left in 2033 after forming the ${$(K.reserve)} reserve, which already includes the first $50,000 payment (no hold-back): median ${$(hb["0%"]["50"])}; at least ${$(hb["0%"]["5"])} in 19 of 20 paths.`,
    "Hold-back = the share of that leftover the team keeps invested for Laura instead of contributing in 2033; it never comes out of the reserve and is not lost: it can be contributed later, once the reserve has been bought and its true cost is known. The IPS already says that 'part of what is left at the start of 2033 would go towards the facility contribution': the hold-back puts a number on 'part'.",
    `Why it is needed: the model prices the reserve at 5.24%, but under the floor rule only about half of it (${$(CV.bonds_p50)} on a typical path) is in Treasuries when 2033 starts; the other ${$(CV.buy_p50)} is bought that January at that day's yields. If yields are 4.00% instead of 5.24%, that part costs ${pc(Y4.factor)} more, about ${$(Y4.extra_p50)} on a typical path; at 3.00%, ${pc(Y3.factor)} more, about ${$(Y3.extra_p50)}.`,
    `What each level covers (Table 4): a 10% hold-back covers a fall in yields to 4.00% in ${pc(Y4.cover["0.10"])} of paths (about 19 in 20, the same standard as the 95% minimum); 20% covers a fall to 3.00% in ${pc(Y3.cover["0.20"])}; 5% would cover 4.00% in only ${pc(Y4.cover["0.05"])}. The paths no hold-back covers are crashes in 2032, where the leftover is small; even at 3.00% the reserve itself is completed in every path.`,
    `What it costs: on a typical path 10% keeps back ${$(hb["0%"]["50"] - hb["10%"]["50"])} and 20% ${$(hb["0%"]["50"] - hb["20%"]["50"])}; every number in Table 5 scales down by the same share.`,
    "It also covers what the model leaves out: our holdings' own swings (Table 2), trading costs, a facility cost overrun, a change in Laura's plans.",
    "[Team: choose the hold-back level and give the reason in your own words; it is a student judgment]",
  ]),
  ...table(4, "The 2033 Contribution at Each Hold-Back", ["Hold-back", "At least (95%)", "Median", "Kept back (median path)", "Covers 2033 yields of 4.00%", "Covers 2033 yields of 3.00%"],
    ["0%", "10%", "20%"].map((k) => [k, $(hb[k]["5"]), $(hb[k]["50"]), $(hb["0%"]["50"] - hb[k]["50"]),
      k === "0%" ? "no margin" : `${pc(Y4.cover[(parseInt(k) / 100).toFixed(2)])} of paths`, k === "0%" ? "no margin" : `${pc(Y3.cover[(parseInt(k) / 100).toFixed(2)])} of paths`]),
    [1200, 1500, 1500, 1760, 1700, 1700], `S&P 500 index as the stock sleeve (Table 2, row 1), 1940-2025 history; all ten payments funded in every row. Covers = the share of paths in which the amount held back is at least the extra cost of completing the reserve if Treasury yields in January 2033 are 4.00% or 3.00% instead of the 5.24% assumed (about half of the reserve is bought then on a typical path; the extra cost is taken in proportion to the whole reserve's). ${SIM}${AI_CREDIT}`),
  h2("The 2031 Range and Our Confidence"),
  write("The co-sponsor range: the minimum at 95% confidence, the median and the upper end for weak, typical and strong markets, and what is uncertain (about 140 words)"),
  ...facts([
    "Form (Pat, 4 Dec; IPS: 'In 2031, Laura Gao gives co-sponsors a range based on good and bad market cases for the 2033 cushion'): the amount is set in 2031, so the report gives a credible range now. For each market case: a minimum at 95% confidence (19 in 20 paths give at least this), the median, and an upper end (the 90th percentile).",
    `Seen from today, before the markets to 2031 are known: at least ${$(hb["0%"]["5"])} with 95% confidence; median ${$(hb["0%"]["50"])}; upper end ${$(hb["0%"]["90"])}. $50,000 or more comes in ${pc(K.p50k, 1)} of paths (about 9 in 10), so do not write '$50,000 with 95% confidence' for today's view.`,
    `From 2031 (Table 5): typical markets give at least ${$(cond[1].q["5"])} (95%), median ${$(cond[1].q["50"])}, upper end ${$(cond[1].q["90"])}; weak markets ${$(cond[0].q["5"])} / ${$(cond[0].q["50"])} / ${$(cond[0].q["90"])}; strong markets ${$(cond[2].q["5"])} / ${$(cond[2].q["50"])} / ${$(cond[2].q["90"])}. $50,000 becomes the 95% minimum once the 2031 balance is at least ${$(K.bal50k)}, which ${pc(K.bal50k_share, 0)} of paths reach.`,
    "In 2031 the team reports the row that matches Laura's actual balance. A hold-back scales every number down (10% -> 90% of each).",
    `Basis: the S&P 500 index as the stock sleeve. Our actual holdings are a sensitivity (Table 2): seen from today their 95% minimum is ${sim[2][3]} against ${sim[0][3]} for the index, and ${sim[6][3]} once the 2028 additions are in.`,
    "What could move it: the market path to 2031; a crash just before 2033 (Figure 5); bond yields when the reserve is formed.",
  ]),
  ...table(5, "The 2033 Facility Contribution Range, by Market Case", ["View", "Balance at the start of 2031", "At least (95% confidence)", "Median", "Upper end (90th percentile)"],
    [["From today (all paths)", "not yet known", $(hb["0%"]["5"]), $(hb["0%"]["50"]), $(hb["0%"]["90"])],
     ...cond.map((c, i) => [`From 2031: ${["weak", "typical", "strong"][i]} markets`, $(c.balance), $(c.q["5"]), $(c.q["50"]), $(c.q["90"])])],
    [2560, 1700, 1700, 1500, 1900],
    `What is left at the start of 2033 after the ${$(K.reserve)} reserve is formed, with no hold-back. Weak, typical and strong markets = the 10th, 50th and 90th percentile balance at the start of 2031. S&P 500 index as the stock sleeve; 1940-2025 history; all ten payments funded in every row. ${SIM}${AI_CREDIT}`),
  ...figure("fig4_range_2031.png", "The 2033 Contribution Range as It Would Look From the Start of 2031",
    `From three possible 2031 balances (weak, typical and strong markets to 2031), no hold-back; each line runs from the 95% minimum to the 90th percentile and the dot is the median; 1940-2025 history. ${SIM}`),
  h2("Language for Co-Sponsors"),
  write("Language Laura could use with co-sponsors (about 100 words) - the team writes it"),
  ...facts([
    "Must contain: the reserve and all ten payments come first; the range for the market case (the minimum at 95% confidence, the median, the upper end: Table 5); that the minimum is not a promise of the median; what could change it; when it becomes firm (the 2031 update, then January 2033); the hold-back.",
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
    "Stress tests (Figure 5): the dot-com bust placed in 2030-2032 still funds every payment but cuts the 2033 leftover by 77%; 2008 in 2032 by 80%; only a -50% year in 2032 breaks the floor: the reserve would be $10,137 short in 2033, which leaves $16,053 of the last payment (2042) unfunded.",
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
    "Prompts: how the research rounds worked (M12, Round 2, wave 3, the universe screen) and who did what; one disagreement and how it was settled (for example: counting the Great Depression or not; dropping Fox; keeping Nvidia although its beta is above its industry's); how the team handled the WInS data problems of 5-6 Nov (Samsung could not be bought; the European orders were replaced by ADRs); a decision you would make differently; what you learned about valuation, risk and the client.",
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

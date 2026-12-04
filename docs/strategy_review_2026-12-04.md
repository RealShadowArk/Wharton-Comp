# Independent critique of the strategy (4 Dec 2026; for Pat, not for the report)

Numbers updated on 4 Dec to the exact figures (`m07/exact.py`, every path of the block bootstrap).

Written as an outside investment professional would review it, using only our own numbers. Anything the team uses
from it goes into the report in the team's own words (Wharton AI policy). It does not propose revising the IPS; it
lists what a judge or a client's adviser is likely to praise or question.

## Strengths

1. **The liabilities are matched with the right asset.** The payments are ten fixed nominal $50,000 amounts. A Treasury
   ladder with one maturity per payment year is the textbook hedge: no credit risk and no reinvestment guesswork for
   those dollars. The ladder is already built, at a blended 5.24%.
2. **The promise comes first, by construction.** The floor rule never lets stock exposure threaten the reserve unless
   stocks fall more than 47.4% in one year; the worst S&P 500 year since 1940 is -36.6%. Payments are funded in 100% of
   simulated paths (1940-2025), 95.02% even with the Great Depression, and 98.7-99.8% with our actual holdings.
3. **Rules over opinions.** Sizes come from the floor rule and a 2% worst-year loss budget, not forecasts or an
   optimizer. The frontier diagnostic supports this: "optimal" weights swing from 0% to 100% on the same data.
4. **Thorough valuation discipline.**
   - DCFs at three betas, bear cases, reverse DCFs and red-flag scores.
   - A management grade.
   - Willingness to correct inputs (the Wolters Kluwer disposal gain, the Trip.com cash flow) and to drop names (Fox).
5. **Diversified and capped.** About 19 effective holdings, no stock above 5%, seven countries, an index core, and
   the hidden overlaps measured (Nvidia 3.5%, Taiwan 4.9%).
6. **Honest about uncertainty.** Two histories, a reverse stress test, crash replays, a one-sided minimum, a hold-back,
   and a range that is re-estimated in 2031 from the actual balance.

## Weaknesses and questions a reviewer would raise

1. **The stocks barely pay for their risk, on our own assumptions.** M02 expects stocks to beat the 5.24% ladder by
   only about 0.26% a year (geometric 5.5% vs 5.24%).
   - Putting all $450,000 in Treasuries at 5.24% leaves about **$199,600** in 2033 with near certainty.
   - The floor rule's median is about the same ($200,284) and its mean only about $22,000 higher ($221,767). About half
     of its paths end below the all-Treasury result, and 1 in 10 leave less than $47,100.
   - Our actual holdings, with no alpha assumed, have a lower median ($186,000).
   - A reviewer will ask why a client who needs certainty takes stock risk for so little expected gain. The best answer
     available within the IPS: the stock sleeve buys a chance of a much larger facility contribution (90th percentile
     about $409,000), and the floor keeps the payments safe either way. Say this openly rather than leave it to be found.
2. **Stock-picking without evidence of skill.** Ten single stocks add their own swings: funding falls from 100% to 98.7%
   with our holdings, and the median leftover falls. Unless the DCFs are right more often than not, an index core would
   give the same expected outcome with less risk and less work. Four of the ten stocks have a beta above their sector
   fund (Nvidia, MediaTek, adidas, Euronet).
3. **The floor rule's known flaw is path dependence.**
   - CPPI sells stocks after falls and buys after rises.
   - A crash just before 2033 leaves a small or zero contribution: the dot-com replay cuts the leftover by 77%, the
     2008 replay by 80%.
   - After a large fall the stock share can stay near zero for good (the "cash lock").
   - Yearly rebalancing means a fall of more than 47% within one year breaks the floor.
4. **Yield risk outside WInS.** Only the WInS ladder is locked. Laura's real plan buys its bonds in 2027 and 2028 at the
   yields of the day; every projection assumes 5.24%. Under the floor rule only about half of the reserve is in
   Treasuries before 2033 on a typical path; the rest is bought in January 2033. If yields fall to 4%, the reserve
   costs up to about $20,000 more. The strongest protection is to buy the plan's ladder as soon as each contribution
   arrives, not only the hold-back.
5. **Return assumptions and the history choice.**
   - Excluding the Great Depression is a judgment that improves the headline from 95.02% to 100%; a reviewer may call
     it optimistic. The shortfall comes only from paths containing 1931, and only after the whole history is shifted
     down to our base-case average (-43.8% becomes -48.8%, past the -47.4% breach point).
   - Several published forecasts for US stocks are below our base case (Vanguard 3.9-5.9%).
   - Keep the sensitivity visible and give the reason for the choice.
6. **Theme and country concentration.**
   - The AI theme runs through Nvidia, MediaTek, Adobe, XLK and VOO's 38% technology weight.
   - Taiwan exposure (MediaTek plus VXUS) carries geopolitical risk.
   - VXUS and the ADRs carry unhedged currency risk.
   - The four sector tilts (9.5%) add complexity for little effect.
7. **Strategy drift after the freeze.**
   - The beta screen, the alpha comparison, the country grades and the management grade arrived after 6 Nov.
   - If they are not clearly framed as evaluation, and as checks inside the IPS's process for the 2028 money, a judge
     may read them as revising the IPS, which the rules forbid.
   - The 2027 holdings were also not chosen with the beta rule, which we now apply to the 2028 names.
8. **Model and data risk.**
   - Consensus forecasts came from secondary sources.
   - Statements are partly Yahoo's standardized data.
   - Some country grades are provisional.
   - Betas come from five unusual years (the 2022 fall and the AI rally).
   - The holdings simulation uses one index and normal shocks; real crashes hit sectors together.
9. **Practical points a real adviser would add.**
   - Trading costs and liquidity of the OTC ADRs (Wolters Kluwer, adidas) and the Taiwan listing.
   - Fund fees are not modelled separately.
   - Taxes are not addressed: is the client's money taxable or held in a charitable vehicle?
10. **The co-sponsor number is wide.**
    - Seen from today, the 95% minimum ($27,571) is about a seventh of the median ($200,284). Co-sponsors may find a
      minimum that low unhelpful.
    - The 2031 update narrows it a lot: on a typical path the 95% minimum is $64,768 (90%: $109,237).
    - Present both views, and explain that the range tightens as 2033 approaches.

## How to use this in the report without revising the IPS

- **Limitations section:** state the 0.26% expected premium, the all-Treasury comparison and the path-dependence of the
  floor rule. That shows understanding rather than weakness.
- **Monitoring:** buy the plan's ladder when each contribution arrives; re-measure the yields in 2033; review the stocks
  against the value tests and red flags.
- **Reflection:** one honest lesson, for example that stock-picking must beat a simple index-plus-ladder plan to earn
  its place.

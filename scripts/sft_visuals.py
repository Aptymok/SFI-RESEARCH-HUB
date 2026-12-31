"""Public SFT-0.1 figure atlas. Only published catalogue records supply numbers."""
from html import escape
from decimal import Decimal
import re

SPEC="/sources/03_SYSTEM_FRICTION_THEORY/SFT-0.1-FROZEN/SPECIFICATION.md/read/"
PROTOCOL="/sources/03_SYSTEM_FRICTION_THEORY/protocols/PROTOCOL-C0-001.md/read/"

def e(value): return escape(str(value),quote=True)

def concept(key,title,summary,svg,source=SPEC):
    return f'''<figure class="sft-figure sft-concept" id="sft-{key}">
    <div class="sft-figure-head"><span class="mono">CONCEPTUAL / HYPOTHESIZED</span><h3>{e(title)}</h3></div>
    <svg class="sft-diagram" viewBox="0 0 560 240" role="img" aria-labelledby="sft-{key}-title sft-{key}-desc">
      <title id="sft-{key}-title">{e(title)}</title><desc id="sft-{key}-desc">{e(summary)} Not measured; qualitative illustration.</desc>
      {svg}
    </svg>
    <figcaption>{e(summary)} <strong>Not measured; no physical units or calibrated field.</strong>
    <a href="{source}">Read the public specification →</a></figcaption></figure>'''

def conceptual_figures():
    # No data or coordinates are inferred. These are topological/qualitative marks.
    field=''.join(f'<path class="sft-field-line" d="M 25 {y} C 165 {y} 165 {y-27} 264 {y-27} S 384 {y} 535 {y}"/>' for y in range(37,202,14))
    field+= '''<ellipse cx="280" cy="112" rx="86" ry="44" class="sft-zone"/>
      <text x="280" y="115" text-anchor="middle" class="sft-small">persistent constraints K(t)</text>
      <circle cx="70" cy="167" r="12" class="sft-node"/><circle cx="490" cy="167" r="12" class="sft-node"/>
      <path class="sft-hyp-path" d="M82 167 C155 201 405 201 478 167"/>
      <text x="70" y="198" text-anchor="middle">X(t)</text><text x="490" y="198" text-anchor="middle">X(t+Δ)</text>
      <text x="280" y="222" text-anchor="middle" class="sft-small">constraint relation / qualitative field</text>'''
    trajectories='''<path class="sft-axis" d="M47 25V196H535"/><text x="47" y="16">State X</text><text x="470" y="223">Time →</text>
      <path class="sft-trajectory" d="M75 161 C155 157 140 60 245 55 S390 149 505 92"/>
      <path class="sft-hyp-path" d="M75 161 C180 158 170 182 260 157 S410 55 505 92"/>
      <circle cx="75" cy="161" r="7" class="sft-node"/><circle cx="505" cy="92" r="7" class="sft-node"/>
      <text x="135" y="44">Path A</text><text x="160" y="188">Path B</text>
      <text x="515" y="76" text-anchor="end">same end state</text>
      <path class="sft-axis" d="M75 205H505"/><text x="290" y="218" text-anchor="middle" class="sft-small">same endpoint displacement D; cost still to be observed</text>'''
    pre='''<path class="sft-axis" d="M35 67H528M35 163H528"/>
      <rect class="sft-zone" x="45" y="36" width="322" height="62"/><rect class="sft-zone" x="45" y="132" width="322" height="62"/>
      <path class="sft-hyp-path" d="M51 72 C105 97 145 42 203 72 S295 46 356 54"/>
      <path class="sft-null-path" d="M51 165 C105 145 145 182 203 158 S295 171 356 159"/>
      <path class="sft-gate" d="M390 22V210"/><text x="390" y="17" text-anchor="middle">Cutoff</text>
      <circle cx="493" cy="67" r="8" class="sft-node"/><text x="493" y="95" text-anchor="middle" class="sft-small">transition</text>
      <text x="493" y="185" text-anchor="middle" class="sft-small">matched null</text>
      <text x="207" y="120" text-anchor="middle">P from pre-transition window only</text><text x="280" y="230" text-anchor="middle" class="sft-small">Held-out discrimination, not hindsight</text>'''
    scales='''<rect x="48" y="28" width="245" height="177" class="sft-zone"/><rect x="76" y="56" width="190" height="122" class="sft-boundary"/>
      <path class="sft-axis" d="M118 99L228 135M118 99L166 147M228 135L166 147"/><circle cx="118" cy="99" r="9" class="sft-node"/><circle cx="228" cy="135" r="9" class="sft-node"/><circle cx="166" cy="147" r="9" class="sft-node"/>
      <text x="59" y="49">Wider boundary</text><text x="88" y="78" class="sft-small">Local boundary</text>
      <path class="sft-hyp-path" d="M298 106H357L375 86"/><path class="sft-hyp-path" d="M298 106H357L375 155"/>
      <rect class="sft-boundary" x="375" y="56" width="145" height="64"/><rect class="sft-zone" x="375" y="133" width="145" height="63"/>
      <text x="447" y="91" text-anchor="middle">Local cost?</text><text x="447" y="170" text-anchor="middle">Wider cost?</text>
      <text x="280" y="230" text-anchor="middle" class="sft-small">No automatic equivalence under aggregation</text>'''
    return ''.join([concept('field','Constraint field, not a force map','The public definition relates state X, interventions U and persistent constraints K to regime change. The lines depict a possible ordering of constraints, not a measured force, velocity or universal scalar.',field),
      concept('path','H1 · Same endpoints, different paths','Compare state displacement with history/persistence terms against independently observed transition costs. Identical endpoints do not establish different cost; that is the question.',trajectories),
      concept('projection','H2 · Predict across an observation cutoff','A pre-transition statistic must discriminate later transition windows from matched null windows without future leakage. No predictive performance is shown.',pre,PROTOCOL),
      concept('scale','H3 · Project at different declared scales','Compare resource and constraint structures under explicit boundaries. A difference must survive sampling error and aggregation-artifact controls.',scales)])

def data_figure(key,title,record,rows,unit,summary):
    # Raw numeric strings originate in the public catalogue. Rect widths are
    # deterministic proportional renderings, not invented time-series points.
    maximum=max(Decimal(v) for group,values in rows for label,v in values)
    chart=[]; table=[]; y=18
    palette=['sft-bar-one','sft-bar-two','sft-bar-three']
    for group,values in rows:
        chart.append(f'<text x="5" y="{y}" class="sft-group-label">{e(group)}</text>');y+=20
        for idx,(label,val) in enumerate(values):
            width=float(Decimal(val)/maximum*290)
            chart.append(f'<text x="5" y="{y+12}">{e(label)}</text><rect class="{palette[idx%len(palette)]}" x="135" y="{y}" width="{width:.3f}" height="15"/><text x="435" y="{y+12}">{e(val)}</text>')
            table.append(f'<tr><th scope="row">{e(group)}</th><td>{e(label)}</td><td>{e(val)}</td></tr>')
            y+=25
        y+=13
    chart.append(f'<text x="135" y="{y}" class="sft-small">0</text><text x="425" y="{y}" text-anchor="end" class="sft-small">{e(maximum)} {e(unit)}</text>')
    evidence=record['id']
    return f'''<figure class="sft-figure sft-evidence" id="sft-{key}" data-evidence-id="{e(evidence)}">
    <div class="sft-figure-head"><span class="mono">REPORTED EXPLORATORY EVIDENCE</span><h3>{e(title)}</h3></div>
    <svg class="sft-diagram sft-chart" viewBox="0 0 560 {y+13}" role="img" aria-labelledby="sft-{key}-title sft-{key}-desc">
      <title id="sft-{key}-title">{e(title)}</title><desc id="sft-{key}-desc">{e(summary)} Exact values in the following table; bar lengths start at zero and use a shared within-figure scale.</desc>
      {''.join(chart)}</svg>
    <table class="sft-values"><caption>Public recorded aggregate values ({e(unit)})</caption>
      <thead><tr><th scope="col">Scope</th><th scope="col">Comparator</th><th scope="col">Value</th></tr></thead><tbody>{''.join(table)}</tbody></table>
    <figcaption>{e(summary)} {e(record['claim_boundary'])} <a href="/evidence/{e(evidence)}/">Inspect evidence, method and source →</a></figcaption></figure>'''

def exact(pattern,source):
    match=re.search(pattern,source)
    if match is None: raise ValueError("SFT figure source schema changed; review chart rather than invent values")
    return match.groups()

def sft_atlas(records):
    p=records['PTE-EXPLORATORY-001']
    cold,inc,totalcold,totalinc=exact(r'Mean final cold CPU ([\d.]+) s vs incremental ([\d.]+) s; total measured build CPU cold ([\d.]+) s vs incremental ([\d.]+) s',p['observed_or_derived_result'])
    n=records['NYC-LOAD-THERMAL-HISTORY-20261226']
    pairs=re.findall(r'(\d+h) n=(\d+) (?:MAE )?([\d.]+)→([\d.]+)',n['observed_or_derived_result'])
    if [x[0] for x in pairs]!=['3h','6h','24h']: raise ValueError("NYC figure source changed")
    u=records['UMASS-SMARTSTAR-TRANSFER-20261226']
    m0,m1,pers=exact(r'A→B raw-unit MAE M0 ([\d.]+), M1 ([\d.]+), persistence ([\d.]+)',u['observed_or_derived_result'])
    empirical=''.join([
      data_figure('pte','PTE · Final execution versus whole path',p,[('Final step',[('Cold',cold),('Incremental',inc)]),('Measured full path',[('Cold',totalcold),('Incremental',totalinc)])],'CPU s','Final incremental CPU is lower, but full measured path CPU is higher.'),
      data_figure('nyc','NYC Zone J · Held-out load prediction',n,[(f'{delay} · n={count}',[('M0',base),('M1',hist)]) for delay,count,base,hist in pairs],'MAE MW','Lower error is better. The direction changes at 24h. Spring also worsens in shorter-delay comparisons.'),
      data_figure('smartstar','Smart* · House-to-house transfer',u,[('A→B',[('State M0',m0),('History M1',m1),('Persistence',pers)])],'raw-unit MAE','Lower error is better. Reverse B→A selects persistence and ties; no reverse numeric results supplied in this public record.')])
    return '''<section class="sft-atlas methodology-registry" id="sft-atlas">
      <div class="kicker">SFT-0.1 / VISUAL RESEARCH ATLAS</div><h2>Field, projections and empirical limits.</h2>
      <p>Read the frozen candidate as a scientific question, not as validated theory. The conceptual diagrams use only the published initial specification. The quantitative figures render exact public catalogue aggregates, not raw measurements or private manuscript figures.</p>
      <nav class="sft-jump" aria-label="SFT figure navigation"><a href="#sft-field">Constraint field</a><a href="#sft-path">History / H1</a><a href="#sft-projection">Projection / H2</a><a href="#sft-scale">Scale / H3</a><a href="#sft-observations">Reported observations</a></nav>
      <div class="sft-grid">'''+conceptual_figures()+'''</div>
      <h2 id="sft-observations">Reported observations, not theoretical validation.</h2>
      <p>These independent scales and units are deliberately not combined. The related formal RETURN result concerns scoped logical verification and is not a measurement of physical friction.</p>
      <div class="sft-grid">'''+empirical+'''</div></section>'''

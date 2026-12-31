"""Optional one-page PDF export. Install reportlab separately if regenerating."""

from pathlib import Path
import json, sys
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import simpleSplit
from reportlab.lib.colors import HexColor

folder = Path(sys.argv[1] if len(sys.argv) > 1 else "results")
data = json.loads((folder / "evaluation.json").read_text())
rounds = json.loads((folder / "improvement.json").read_text())
pdf = Canvas(str(folder / "design.pdf"), pagesize=(595, 842))
pdf.setTitle("The Daily Eight | Design and evaluation")
ink = "#112F38"
green = "#016750"


def label(x, y, s, size=11, bold=False, color=ink):
    pdf.setFillColor(HexColor(color))
    pdf.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    pdf.drawString(x, y, s)


def block(y, title, copy):
    label(38, y, title, 13, True, green)
    lines = simpleSplit(copy, "Helvetica", 10.5, 518)
    for i, line in enumerate(lines):
        label(38, y - 17 - i * 13, line, 10.5)
    return y - 17 - len(lines) * 13 - 14


label(
    38,
    798,
    "THE DAILY EIGHT   /   ENGINEERING NOTE                                     JEGAPRIYAN D",
    10,
    True,
    green,
)
label(38, 754, "How hard should the news be?", 28, True)
label(
    38,
    730,
    "Target 5 or 6 solves per reader. A perfect score is a signal to make the next grid harder.",
    11,
)
y = block(
    696,
    "01    Ground each blank in a report",
    "Each dated packet pairs Guardian headlines with a weighted vocabulary computed over full article paragraphs. The bundled feeds include short editorial paraphrases. The creator masks eligible words in those facts, checks their presence in the source and rejects clues that disclose another fill. Seeded restarts grow eight crossing entries on a 9 x 9 board. A legal grid takes precedence over hitting the requested mix exactly.",
)
y = block(
    y,
    "02    Give each reader the right information",
    "Every persona gets headlines. Only the specialist also gets the full-text term index for that subject. Readers rank candidates by clue overlap, phrase neighbours, frequency and confirmed crossings. A separate referee returns only correct or incorrect. Each fresh reader stops after 3, 4 or 6 consecutive misses. No reader sees the filled grid, URLs, unmasked facts or answer key.",
)
q = [rounds[0]["headline_quota_before"]] + [r["headline_quota_after"] for r in rounds]
y = block(
    y,
    "03    Learn one control from play",
    "Each score below five contributes its shortfall. Above six it contributes a negative surplus. Average the three errors and move the headline quota by up to two, with a one-step minimum for nonzero net error. Five rounds gave "
    + " > ".join(map(str, q))
    + ". Round five went too far for two fans, so the creator reduced headline coverage. It never saw evaluation feedback.",
)
label(38, y, "04    Same-day comparisons with the reader frozen", 13, True, green)
y -= 26
for i, row in enumerate(
    [["News day", "Initial creator", "Learned creator"]]
    + [
        [
            r["day"],
            "   /   ".join(map(str, r["before"])),
            "   /   ".join(map(str, r["after"])),
        ]
        for r in data["days"]
    ]
):
    pdf.setFillColor(HexColor("#DCF2E9" if not i else "#F2F6F6"))
    pdf.rect(38, y - 5, 519, 19, fill=1, stroke=0)
    for x, s in zip([47, 218, 393], row):
        label(x, y, s, 10, not i)
    y -= 21
label(
    38,
    y,
    "Scores in order of sports, entertainment and current affairs. All three files passed the supplied checker.",
    9,
)
y -= 18
a, b = data["before"], data["after"]
label(
    38,
    y,
    f"Within target: {a['in_band']}/9 to {b['in_band']}/9. Mean distance to target: {a['mean_band_distance']:.2f} to {b['mean_band_distance']:.2f} words.",
    11,
    True,
)
y = block(
    y - 31,
    "05    Why keep it small?",
    "An LLM judge would add cost and variance. Maximising solves would reward trivial clues. A deterministic retrieval player makes failures reproducible, but misses synonyms and humour, forgets prior news and overvalues headline phrasing. The comparison measures calibration to this reader on three days, with no claim about human enjoyment. Development runs informed the reader design before the recorded experiment. The dates were held out of the learning loop, not blind to the developer.",
)
assert y > 34, y
pdf.save()

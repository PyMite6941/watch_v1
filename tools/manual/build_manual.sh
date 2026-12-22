#!/bin/sh
# Builds docs/MANUAL.pdf, the printable owner's manual, from docs/USER_GUIDE.md.
#
#   sh tools/manual/build_manual.sh
#
# Needs pandoc (pandoc.org) and WeasyPrint (python3 -m pip install weasyprint) or Chrome.
# Without them you can still make the PDF by hand: open the HTML this writes
# (build/manual.html) in any browser and print it to PDF, A5 paper.
# After changing docs/USER_GUIDE.md, run this again and commit the new PDF with it.
set -e
cd "$(dirname "$0")/../.."
mkdir -p build
FW=$(sed -n 's/#define FW_VERSION "\(.*\)"/\1/p' firmware/watch_v1/config.h)

# The guide, minus links to files a printed page cannot open, plus a cover and the screen pictures.
python3 - "$FW" > build/manual.md <<'PY'
import re, sys
fw = sys.argv[1]
text = open('docs/USER_GUIDE.md', encoding='utf-8').read()
text = re.sub(r'\[([^\]]+)\]\((?!https?:)[^)]+\)', r'\1', text)           # [ADDONS.md](ADDONS.md) -> ADDONS.md
text = re.sub(r'^# .*\n', '', text, count=1)                               # the cover has the title
cover = f'''<div class="cover">
<h1>Your watch</h1>
<p>Owner's manual</p>
<img src="docs/images/screens_cover.png" alt="">
<p>Firmware {fw}</p>
</div>
'''
screens = '''
<div class="screens">

## What the screens look like

Every page, the page list, the Power list and the radar test screen, drawn by the watch's own screen code.

<img src="docs/images/screens.png" alt="All the screens">
</div>
'''
open('build/cover.html', 'w', encoding='utf-8').write(cover)
sys.stdout.write(text + screens)
PY

pandoc build/manual.md -f markdown -t html5 --standalone --toc --toc-depth=2 \
  --metadata pagetitle="Your watch: owner's manual" --metadata toc-title="Contents" \
  --include-before-body build/cover.html --css tools/manual/manual.css --embed-resources \
  -o build/manual.html

# HTML -> PDF with WeasyPrint (python3 -m pip install weasyprint), or Chrome/Chromium if that is what you have.
if python3 -c "import weasyprint" 2>/dev/null; then
  python3 -c "import weasyprint; weasyprint.HTML('build/manual.html').write_pdf('docs/MANUAL.pdf')"
else
  CHROME=$(command -v google-chrome || command -v chromium || true)
  if [ -z "$CHROME" ]; then echo "Open build/manual.html in a browser and print it to PDF (A5)."; exit 0; fi
  "$CHROME" --headless --disable-gpu --no-pdf-header-footer --print-to-pdf=docs/MANUAL.pdf "file://$(pwd)/build/manual.html"
fi
echo "Wrote docs/MANUAL.pdf"

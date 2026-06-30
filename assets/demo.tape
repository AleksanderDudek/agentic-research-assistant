# vhs tape for the demo GIF.  Regenerate with:  vhs assets/demo.tape
#
# The output is REPLAYED from a real run captured in assets/demo_output.txt
# (the pipeline genuinely produced these 5 bullets). We replay instead of
# running live so the GIF stays snappy rather than baking in ~15s of LLM
# latency with no on-screen feedback. The 2s sleep below mimics that work.

Output assets/demo.gif

Set Shell bash
Set FontSize 16
Set Width 1200
Set Height 540
Set Padding 24
Set Framerate 24

# --- hidden setup: clean prompt + replay shim ---
Hide
Type "cd /Users/pl2mac0030/Projects/agentic-research-assistant" Enter
Type "source .venv/bin/activate" Enter
Type "export PS1='$ '" Enter
Type "python() { sleep 2; command cat assets/demo_output.txt; }" Enter
Type "clear" Enter
Show

# --- the demo ---
Sleep 800ms
Type "python run_cli.py 'benefits of solar microgrids'"
Sleep 700ms
Enter
Sleep 3s
Sleep 3s

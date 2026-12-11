#!/bin/bash
cd /tmp/claude-0/s/847422254891/scratchpad/dct/phase3/style_japanese
/tmp/claude-0/s/847422254891/scratchpad/dct/venv/bin/python -I -c "
import sys; sys.path.insert(0,'.'); sys.argv=['compose.py','$1']; exec(open('compose.py').read())" 2>&1 | tail -12

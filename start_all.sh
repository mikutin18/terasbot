#!/bin/bash
cd ~/Livebotti
source venv/bin/activate
pkill -f "python main.py" > /dev/null 2>&1
nohup python main.py > bot.log 2>&1 &
echo "🚀 Botti käynnistetty!"
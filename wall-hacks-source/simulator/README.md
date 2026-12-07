# Simulator

Open `wall-hacks-simulator.html` in any browser (it is self-contained). To rebuild it from the kit's room page:

```bash
python3 build.py ~/wifi-sensing-kit/kit/web/room.html ~/wifi-sensing-kit/kit/web/assets/bg-16x9.png mock.js wall-hacks-simulator.html
```

`mock.js` replaces the boards and server: it simulates the 9 links, records calibration windows and runs the same KNN (k = 7).

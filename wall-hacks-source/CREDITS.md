# Credits

We built on these open-source projects and datasets. They are downloaded during setup, not copied here,
except where noted.

| Project | Used for | License |
| --- | --- | --- |
| [RuView](https://github.com/ruvnet/RuView) `esp32-csi-node` v0.8.8 | CSI firmware on the ESP32-S3 boards | MIT |
| [wifi-sensing-kit](https://github.com/andrisgauracs/wifi-sensing-kit) (Andris Gauracs) | Patch that lets boards measure each other (9 links), build/flash/discover scripts, the server and room page our dashboard change applies to. `simulator/` reuses its room page. | MIT |
| [ESP-IDF](https://github.com/espressif/esp-idf) 5.5 (Espressif) | Building and flashing firmware | Apache-2.0 |
| LoFi dataset | Dataset track: KNN vs SVM comparison | See dataset terms |
| NumPy, scikit-learn | Features and models | BSD |

Our team's work: board setup and provisioning (including the `--password-file` workaround), room
calibration, the presence + location dashboard change, the `mywifi` rewrite, the A&T Wall Hacks
dashboard and website, the simulator, and the KNN evaluation.

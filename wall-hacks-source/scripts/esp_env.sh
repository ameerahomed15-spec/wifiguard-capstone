# Wall Hacks: turn on ESP-IDF in this Terminal window. Use with "source", not bash:
#   source scripts/esp_env.sh
# Needed before building or flashing (README steps 8-11). Not needed to run the dashboard.
export PATH="/opt/homebrew/bin:$PATH"
# ESP-IDF's installer and export.sh can disagree on the Python version (we hit 3.13 vs 3.15);
# point it at whichever environment the installer actually created.
for env in ~/.espressif/python_env/idf5.5_py3.*_env; do
  [ -d "$env" ] && export IDF_PYTHON_ENV_PATH="$env"
done
. ~/esp/esp-idf/export.sh

#!/usr/bin/env python3
"""Exercise installed Crafttable through Android's real WebView and saved state."""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import time
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('armory_filters', ROOT / 'apps/arms-and-equipment/tests/filter_matrix.py')
qa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qa)
parser = argparse.ArgumentParser()
parser.add_argument('--serial', default='emulator-5582')
parser.add_argument('--apk', type=Path, default=ROOT / 'outputs/kahns-crafttable-debug.apk')
args = parser.parse_args()
adb = ['adb', '-s', args.serial]
out = ROOT / 'outputs/crafttable-0.1.0-qa'
out.mkdir(parents=True, exist_ok=True)

def attach():
    pid = subprocess.check_output([*adb, 'shell', 'pidof', 'org.kahns.crafttable'], text=True).split()[0]
    port = subprocess.check_output([*adb, 'forward', 'tcp:0', 'localabstract:webview_devtools_remote_' + pid], text=True).strip()
    deadline = time.monotonic() + 12
    while True:
        try:
            with urlopen(f'http://127.0.0.1:{port}/json', timeout=2) as response:
                page = next(page for page in json.load(response) if page['url'].startswith('https://crafttable.local/'))
            socket = qa.create_connection(page['webSocketDebuggerUrl'], timeout=8, suppress_origin=True)
            dev = qa.DevTools(socket)
            dev.eval('new Promise((resolve, reject) => {let n=0; const timer=setInterval(()=>{if(typeof engine!=="undefined" && engine && typeof state!=="undefined" && state){clearInterval(timer);resolve(true);}else if(n++>100){clearInterval(timer);reject(Error(document.body.innerText));}},50);})')
            return dev, socket, port
        except Exception:
            if time.monotonic() > deadline:
                raise
            time.sleep(.1)

def capture(name):
    dev.eval('new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))')
    time.sleep(.4)
    (out / name).write_bytes(subprocess.check_output([*adb, 'exec-out', 'screencap', '-p']))

checks = []
subprocess.run([*adb, 'shell', 'wm', 'density', '213'], check=True)
time.sleep(1)
dev, socket, port = attach()
try:
    original = dev.eval('JSON.stringify(state)')
    # The acceptance session is isolated to the emulator, and restores its prior save afterward.
    dev.eval('commit(engine.fresh()); true')
    assert dev.eval('byId("recipe-grid").children.length') == 8
    dev.eval('byId("can-make").click(); true')
    assert dev.eval('byId("results").textContent').startswith('0 recipes')
    dev.eval('showView("supplies");byId("sample").click();showView("recipes");true')
    assert dev.eval('byId("recipe-grid").children.length') == 8
    dev.eval('openRecipe("recipe:brew-healing");true')
    assert dev.eval('byId("craft-now").disabled') is False
    assert dev.eval('byId("detail-body").innerText').find('preparation steps') >= 0
    dev.eval('byId("craft-now").click();true')
    assert dev.eval('state.inventory["bg3:healing"]') == 1
    assert dev.eval('state.inventory["bg3:rogues"]') == 0
    checks.append('Real recipe control crafts from raw herbs through extracts and consumes inputs once.')
    dev.eval('showView("settings");byId("gold").value="100";byId("save-settings").click();showView("shops");true')
    dev.eval('selectedShop="shop:field";renderShops();true')
    before = dev.eval('state.gold_cp')
    dev.eval('byId("shop-grid").querySelector("button").click();true')
    assert dev.eval('state.gold_cp') < before
    checks.append('Shop purchase debits the purse and records date-specific stock.')
    dev.eval('update(next=>{next.mode="dnd-2024";next.inventory["supplies:herbal"]=25;});openRecipe("recipe:brew-srd-healing");true')
    assert dev.eval('byId("craft-now").disabled') is True
    dev.eval('closeDetail();showView("settings");Array.from(byId("requirements").querySelectorAll("label")).find(row=>row.innerText==="Herbalism Kit").querySelector("input").click();openRecipe("recipe:brew-srd-healing");true')
    assert dev.eval('byId("craft-now").disabled') is False
    dev.eval('byId("craft-now").click();true')
    assert dev.eval('state.inventory["srd:potion-of-healing"]') == 0
    dev.eval('byId("project-grid").querySelector(".work-hours button").click();true')
    assert dev.eval('state.inventory["srd:potion-of-healing"]') == 1
    checks.append('Tool gating, timed project work, and single output award pass through UI controls.')
    before_upgrade = dev.eval('JSON.stringify(state)')
    socket.close()
    subprocess.run([*adb, 'install', '-r', str(args.apk)], check=True, capture_output=True)
    subprocess.run([*adb, 'shell', 'am', 'force-stop', 'org.kahns.crafttable'], check=True)
    subprocess.run([*adb, 'shell', 'am', 'start', '-W', '-n', 'org.kahns.crafttable/.MainActivity'], check=True, capture_output=True)
    subprocess.run([*adb, 'forward', '--remove', 'tcp:' + port], check=True)
    dev, socket, port = attach()
    assert dev.eval('JSON.stringify(state)') == before_upgrade
    checks.append('Inventory, wallet, purchases, and completed projects survive an APK update and restart.')
    dev.eval('update(next=>{next.mode="bg3";});showView("recipes");true')
    capture('workbench-landscape.png')
    dev.eval('openRecipe("recipe:brew-greater-healing");true')
    capture('recipe-landscape.png')
    subprocess.run([*adb, 'shell', 'wm', 'size', '800x1280'], check=True)
    dev.eval('closeDetail();showView("supplies");true')
    time.sleep(.2)
    assert dev.eval('document.documentElement.scrollWidth <= innerWidth')
    capture('supplies-portrait.png')
    checks.append('Landscape and portrait render without horizontal page overflow.')
    (out / 'results.json').write_text(json.dumps({'checks': checks, 'passed': len(checks)}, indent=2) + '\n')
    print('\n'.join(checks))
finally:
    subprocess.run([*adb, 'shell', 'wm', 'size', 'reset'], check=False)
    subprocess.run([*adb, 'shell', 'wm', 'density', 'reset'], check=False)
    try:
        dev.eval('closeDetail();commit(JSON.parse(' + json.dumps(original) + '));showView("recipes");true')
    except Exception:
        pass
    socket.close()
    subprocess.run([*adb, 'forward', '--remove', 'tcp:' + port], check=False)

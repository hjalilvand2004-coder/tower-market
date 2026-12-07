#!/bin/bash
# ساخت APK بازار برج بدون Gradle — aapt2 + javac + d8 + zipalign + apksigner
set -e

SDK=/home/z/my-project/relwork/android-sdk
BT="$SDK/android-14"                       # build-tools 34
PLATFORM="$SDK/android-34/android.jar"
JAVA=/home/z/my-project/relwork/jdk/bin
APP=/home/z/my-project/download/tower-mobile-android
OUT=/home/z/my-project/relwork/apkbuild
APK_OUT=/home/z/my-project/download/TowerMarket-Mobile-1.6.0.apk

mkdir -p "$OUT"
rm -rf "$OUT"/gen "$OUT"/classes "$OUT"/res.zip "$OUT"/base.apk "$OUT"/aligned.apk
mkdir -p "$OUT/gen" "$OUT/classes"

echo "== aapt2 compile =="
"$BT/aapt2" compile --dir "$APP/res" -o "$OUT/res.zip"

echo "== aapt2 link =="
"$BT/aapt2" link -o "$OUT/base.apk" \
  -I "$PLATFORM" \
  --manifest "$APP/AndroidManifest.xml" \
  -R "$OUT/res.zip" \
  --java "$OUT/gen" \
  --min-sdk-version 23 --target-sdk-version 34 \
  --auto-add-overlay

echo "== javac =="
"$JAVA/javac" -source 8 -target 8 -nowarn -encoding UTF-8 \
  -classpath "$PLATFORM" \
  -d "$OUT/classes" \
  "$APP/src/com/towermarket/app/MainActivity.java" \
  "$OUT/gen/com/towermarket/app/R.java"

echo "== d8 =="
find "$OUT/classes" -name "*.class" > "$OUT/classes.list"
"$BT/d8" --release --min-api 23 --lib "$PLATFORM" \
  --output "$OUT" $(cat "$OUT/classes.list")
[ -f "$OUT/classes.dex" ] || { echo "d8 failed"; exit 1; }

echo "== package dex =="
(cd "$OUT" && zip -qj base.apk classes.dex)

echo "== zipalign =="
"$BT/zipalign" -f -p 4 "$OUT/base.apk" "$OUT/aligned.apk"

echo "== keystore + sign =="
KS="$OUT/tower-debug.keystore"
if [ ! -f "$KS" ]; then
  "$JAVA/keytool" -genkeypair -v \
    -keystore "$KS" -storetype PKCS12 -storepass android -keypass android \
    -alias androiddebugkey -keyalg RSA -keysize 2048 -validity 10000 \
    -dname "CN=Android Debug,O=TowerMarket,C=IR" >/dev/null 2>&1
fi
"$BT/apksigner" sign --ks "$KS" --ks-pass pass:android --key-pass pass:android \
  --out "$APK_OUT" "$OUT/aligned.apk"

echo "== verify =="
"$BT/apksigner" verify --print-certs "$APK_OUT" | head -4
"$BT/aapt2" dump badging "$APK_OUT" | head -3
ls -lh "$APK_OUT" | awk '{print "APK:", $9, $5}'

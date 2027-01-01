#!/usr/bin/env bash
# IronGuard 2: build a game file from a saved edit and upload it to the headset.
#
#   action.sh setup  [options]        first use: get the game file and make the editor's data (see setup.py --help)
#   action.sh build  [changes.json]   build a game file (default: newest edit in ~/Downloads)
#   action.sh upload [name]           upload a built game file (default: the newest build)
#   action.sh both   [changes.json]   build, then upload the result
#   action.sh restore                 upload the original game file again
#   action.sh list                    show the built game files
#   action.sh download                build nothing: copy the game file from the headset to game/downloads
#   action.sh finish                  (--mtp only) finish an upload that was sent but could not be put in place
#   action.sh check                   (--mtp only) show the game's folder on the headset and test writing there
#
# Upload, restore and download go through adb: switch on developer mode, connect the headset by USB and
# allow USB debugging. The game is stopped before an upload.
# Add --mtp to use file transfer (MTP) instead, which needs no developer mode; close the game first.
#
# The original game file (see setup.py) is only read, never written.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OBB="main.811.com.XlabDigital.IronGuard2.obb"
PKG="com.XlabDigital.IronGuard2"
ORIGINAL="$(python3 -c 'import sys;sys.path.insert(0,sys.argv[1]);sys.dont_write_bytecode=True;import build;print(build.SRC)' "$HERE")"
MODS="$HERE/builds"
REMOTE="/sdcard/Android/obb/$PKG"
DOWNLOADS="$HERE/game/downloads"
ADB=1
NO_MTP="the game's folder was not found on the headset over file transfer. Connect the headset by USB, allow access to files inside the headset, and check that your file manager can open it."

die() { echo "Error: $*" >&2; exit 1; }
usage() { sed -n '2,18p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; }

find_adb() {
    if command -v adb >/dev/null 2>&1; then command -v adb
    elif [ -x "$HOME/bin/adb" ]; then echo "$HOME/bin/adb"
    else die "adb not found. Put it in your PATH or in ~/bin."; fi
}

mtp_dir() {       # address of the game's OBB folder on the headset, for gio (IG2_MTP_DIR overrides)
    local root store dir roots=0 stores=0
    if [ -n "${IG2_MTP_DIR:-}" ]; then echo "${IG2_MTP_DIR%/}"; return 0; fi
    while IFS= read -r root; do
        roots=$((roots+1))
        gio mount "$root" >/dev/null 2>&1 || true
        while IFS= read -r store; do
            stores=$((stores+1))
            dir="${store%/}/Android/obb/$PKG"
            if gio info "$dir" >/dev/null 2>&1; then echo "$dir"; return 0; fi
        done < <(gio list -u "$root" 2>/dev/null)
    done < <(gio mount -li 2>/dev/null | grep -o 'mtp://[^ ]*' | sort -u)
    if [ "$roots" = 0 ]; then echo "Found no device in file-transfer mode." >&2
    elif [ "$stores" = 0 ]; then echo "Found the headset, but it shows no storage: it is not giving access to its files right now." >&2
    else echo "Found the headset and its storage, but not the folder Android/obb/$PKG in it." >&2; fi
    return 1
}

mtp_size() {      # size in bytes of a file on the headset, empty when it is not there
    gio info -a standard::size "$1" 2>/dev/null | sed -n 's/.*standard::size: *//p' || true
}

mtp_swap() {      # make the uploaded <obb>.upload in folder <dir> the game file
    local dir="$1" tmp="$OBB.upload" old="$OBB.old"
    if gio info "$dir/$OBB" >/dev/null 2>&1; then
        if ! gio remove "$dir/$OBB" 2>/dev/null; then
            echo "The headset does not let the old game file be deleted; moving it aside instead."
            gio remove "$dir/$old" >/dev/null 2>&1 || true
            gio rename "$dir/$OBB" "$old" >/dev/null 2>&1 \
                || die "the old game file on the headset can be neither deleted nor renamed. The new one is there as $tmp. Restart the headset, connect it again and run: $0 finish"
        fi
    fi
    gio rename "$dir/$tmp" "$OBB" >/dev/null \
        || die "could not rename $tmp to $OBB on the headset. Restart the headset, connect it again and run: $0 finish"
    gio remove "$dir/$old" >/dev/null 2>&1 || true
}

do_finish() {     # finish an upload that stopped after sending: put <obb>.upload in place
    local dir size
    command -v gio >/dev/null 2>&1 || die "gio not found (it comes with glib; the headset also needs gvfs with MTP support)."
    dir="$(mtp_dir)" || die "$NO_MTP"
    size="$(mtp_size "$dir/$OBB.upload")"
    [ -n "$size" ] || die "there is no unfinished upload ($OBB.upload) on the headset."
    echo "Unfinished upload on the headset: $size bytes"
    mtp_swap "$dir"
    echo "Done: the headset now has this file ($(mtp_size "$dir/$OBB") bytes). Start the game to test."
}

mtp_push() {      # copy <file> to the headset over file transfer and compare the size
    local file="$1" dir size got tmp
    command -v gio >/dev/null 2>&1 || die "gio not found (it comes with glib; the headset also needs gvfs with MTP support)."
    dir="$(mtp_dir)" || die "$NO_MTP"
    size="$(stat -c %s "$file")"
    echo "Close the game in the headset first, if it is running."
    echo "Uploading $file ($size bytes) over file transfer"
    # Sent under a temporary name and renamed afterwards: the headset refuses a new file that has the name of
    # an existing one, and this way the old file stays until the new one is complete.
    tmp="$OBB.upload"
    gio remove "$dir/$tmp" >/dev/null 2>&1 || true
    gio copy -p "$file" "$dir/$tmp"
    echo
    got="$(mtp_size "$dir/$tmp")"
    [ "$got" = "$size" ] || die "the upload on the headset is ${got:-missing}, expected $size bytes. The old game file is still in place. Upload again."
    mtp_swap "$dir"
    got="$(mtp_size "$dir/$OBB")"
    [ "$got" = "$size" ] || die "the file on the headset is ${got:-missing}, expected $size bytes. Upload again."
    echo "Done: the headset now has this file ($got bytes). Start the game to test."
}

do_download() {   # copy the game file from the headset to a new folder in game/downloads
    local dir dest size got f same="" adb
    dest="$DOWNLOADS/$(date '+%Y-%m-%d_%H%M%S')"
    if [ "$ADB" = 1 ]; then
        adb="$(find_adb)"
        [ "$("$adb" get-state 2>/dev/null || true)" = "device" ] \
            || die "no headset found. Connect it by USB and allow USB debugging inside the headset."
        size="$("$adb" shell stat -c %s "$REMOTE/$OBB" 2>/dev/null | tr -d '\r')"
        [[ "$size" =~ ^[0-9]+$ ]] || die "the game's folder on the headset has no $OBB"
        mkdir -p "$dest"
        echo "Downloading the game file from the headset ($size bytes)"
        "$adb" pull "$REMOTE/$OBB" "$dest/$OBB"
    else
        command -v gio >/dev/null 2>&1 || die "gio not found (it comes with glib; the headset also needs gvfs with MTP support)."
        dir="$(mtp_dir)" || die "$NO_MTP"
        size="$(mtp_size "$dir/$OBB")"
        [ -n "$size" ] || die "the game's folder on the headset has no $OBB"
        mkdir -p "$dest"
        echo "Downloading the game file from the headset ($size bytes)"
        gio copy -p "$dir/$OBB" "$dest/$OBB"
        echo
    fi
    got="$(stat -c %s "$dest/$OBB")"
    [ "$got" = "$size" ] || die "the copy is $got bytes, expected $size. Download again."
    echo "Saved: $dest/$OBB"
    for f in "$ORIGINAL" "$MODS"/*/"$OBB"; do
        [ -f "$f" ] && [ "$(stat -c %s "$f")" = "$size" ] && cmp -s "$f" "$dest/$OBB" || continue
        if [ "$f" = "$ORIGINAL" ]; then same="the original game file"; else same="your build '$(basename "$(dirname "$f")")'"; fi
        break
    done
    if [ -n "$same" ]; then echo "It is identical to $same."; else echo "It is not the original and none of your builds."; fi
}

do_check() {      # show the game's folder on the headset and try to write a small file in it
    local dir tmp t
    command -v gio >/dev/null 2>&1 || die "gio not found (it comes with glib; the headset also needs gvfs with MTP support)."
    dir="$(mtp_dir)" || die "$NO_MTP"
    echo "Folder on the headset: $dir"
    echo "Contents:"
    gio list -l "$dir" || true
    echo "Free space (bytes): $(gio info -f -a filesystem::free "$dir" 2>/dev/null | sed -n 's/.*filesystem::free: *//p')"
    tmp="$(mktemp)"; echo "IronGuard 2 write test" > "$tmp"
    t="$dir/ig2_write_test.txt"
    if gio copy "$tmp" "$t"; then
        echo "Writing a new file in this folder: works"
        if gio remove "$t"; then echo "Deleting it again: works"; else echo "Deleting it again: FAILED (remove ig2_write_test.txt by hand)"; fi
    else
        echo "Writing a new file in this folder: FAILED"
    fi
    rm -f "$tmp"
}

newest_edit() {   # newest editor changes file in ~/Downloads
    local f
    while IFS= read -r f; do
        if grep -q '"game": *"IronGuard2' "$f" 2>/dev/null; then echo "$f"; return; fi
    done < <(ls -t "$HOME"/Downloads/*.json 2>/dev/null)
}

newest_build() {  # newest built game file in a subfolder of builds
    ls -t "$MODS"/*/"$OBB" 2>/dev/null | head -n 1
}

do_build() {
    local edit="${1:-}"
    if [ -z "$edit" ]; then
        edit="$(newest_edit)"
        [ -n "$edit" ] || die "no saved edit found in ~/Downloads. Give the file: action.sh build <changes.json>"
        echo "Using the newest saved edit: $edit"
    fi
    [ -f "$edit" ] || die "file not found: $edit"
    [ -f "$ORIGINAL" ] || die "original game file not found: $ORIGINAL"
    python3 "$HERE/build.py" "$edit" | sed '/^To install:/,$d'
    [ "${PIPESTATUS[0]}" -eq 0 ] || exit 1
}

push() {          # push <file> to the headset and compare the size
    local file="$1" adb size got
    [ -f "$file" ] || die "file not found: $file"
    if [ "$ADB" != 1 ]; then mtp_push "$file"; return; fi
    adb="$(find_adb)"
    [ "$("$adb" get-state 2>/dev/null || true)" = "device" ] \
        || die "no headset found. Connect it by USB and allow USB debugging inside the headset."
    size="$(stat -c %s "$file")"
    echo "Stopping the game on the headset"
    "$adb" shell am force-stop "$PKG" || true
    echo "Uploading $file ($size bytes)"
    "$adb" push "$file" "$REMOTE/$OBB"
    got="$("$adb" shell stat -c %s "$REMOTE/$OBB" | tr -d '\r')"
    [ "$got" = "$size" ] || die "the file on the headset is $got bytes, expected $size. Upload again."
    echo "Done: the headset now has this file ($got bytes). Start the game to test."
}

do_upload() {
    local name="${1:-}" file
    if [ -n "$name" ]; then
        file="$MODS/$name/$OBB"
        [ -f "$file" ] || die "no build named '$name'. See: action.sh list"
    else
        file="$(newest_build)"
        [ -n "$file" ] || die "nothing built yet. Run: action.sh build"
        echo "Using the newest build: $(basename "$(dirname "$file")")"
    fi
    push "$file"
}

do_list() {
    local f found=0
    while IFS= read -r f; do
        found=1
        printf '%-28s %s  %s bytes\n' "$(basename "$(dirname "$f")")" "$(date -r "$f" '+%Y-%m-%d %H:%M')" "$(stat -c %s "$f")"
    done < <(ls -t "$MODS"/*/"$OBB" 2>/dev/null)
    [ "$found" = 1 ] || echo "Nothing built yet."
}

args=()
for a in "$@"; do
    case "$a" in
        --adb) ADB=1 ;;
        --mtp) ADB=0 ;;
        *) args+=("$a") ;;
    esac
done
set -- "${args[@]+"${args[@]}"}"

case "${1:-}" in
    setup)   shift; exec python3 "$HERE/setup.py" "$@" ;;
    build)   do_build "${2:-}"; echo; echo "Upload it with: $0 upload" ;;
    upload)  do_upload "${2:-}" ;;
    both)    do_build "${2:-}"; echo; do_upload "" ;;
    restore) echo "Restoring the original game file"; push "$ORIGINAL" ;;
    list)    do_list ;;
    download) do_download ;;
    check)   do_check ;;
    finish)  do_finish ;;
    ""|help|-h|--help) usage ;;
    *)       usage; die "unknown command: $1" ;;
esac

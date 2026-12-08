#!/usr/bin/env python3
"""Every tap on the grid is written down, with what it was taken to be.

The pattern sent came out as the dots one column to the right of the ones
drawn, which is either the finger's place being read wrong or the place being
counted wrong. Which it is cannot be told from the answer alone: the place the
tap arrived at and the dot it was taken for are both needed.
"""

import pathlib

DECRYPT = pathlib.Path("crates/skyward-ui/src/app/decrypt.rs")

OLD = '''        let reach = t.m.dp(widgets::PATTERN_REACH_DP);
        let dots = widgets::pattern_dots(cx, cy, span);
        if let Some(i) = dots.iter().position(|&(dx, dy)| (dx - x).hypot(dy - y) < reach) {
            self.join(t, i);
        }'''

NEW = '''        let reach = t.m.dp(widgets::PATTERN_REACH_DP);
        let dots = widgets::pattern_dots(cx, cy, span);
        let hit = dots.iter().position(|&(dx, dy)| (dx - x).hypot(dy - y) < reach);
        trace_note(&format!(
            "pattern: tap {x:.1},{y:.1} centre {cx:.1},{cy:.1} span {span:.1} reach {reach:.1} -> {hit:?}"
        ));
        if let Some(i) = hit {
            self.join(t, i);
        }'''

HELPER = '''

/// Writes a line about a pattern into the recovery log, for a build that is
/// being looked into.
fn trace_note(line: &str) {
    use std::io::Write;
    if let Ok(mut kept) = std::fs::OpenOptions::new().create(true).append(true).open("/skyward/run/recovery.log") {
        let _ = writeln!(kept, "{line}");
    }
}
'''


def main() -> None:
    text = DECRYPT.read_text()
    if "fn trace_note" in text:
        print("trace-log: already there")
        return
    if OLD not in text:
        print("trace-log: no anchor")
        return
    text = text.replace(OLD, NEW, 1)
    DECRYPT.write_text(text + HELPER)
    print("trace-log: applied")


if __name__ == "__main__":
    main()

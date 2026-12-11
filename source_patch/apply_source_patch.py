"""Apply to a clean TypesettingTools/Aegisub v3.4.2 source checkout, not an installed EXE."""
from pathlib import Path
import argparse

HERE = Path(__file__).resolve().parent

def once(s, old, new):
    if s.count(old) != 1:
        raise ValueError('Expected exactly one anchor: ' + old)
    return s.replace(old, new, 1)

def wx_utf8(text):
    return 'wxString::FromUTF8("' + ''.join('\\x%02x' % b for b in text.encode('utf-8')) + '")'

CMD = '''struct jart_remove_comments final : public validate_sel_nonempty {
    CMD_NAME("edit/jart/remove_comments")
    CMD_ICON(delete_button)
    wxString StrMenu(const agi::Context *) const override { return LABEL; }
    wxString StrDisplay(const agi::Context *) const override { return LABEL; }
    wxString StrHelp() const override { return HELP; }
    void operator()(agi::Context *c) override {
        bool changed = false;
        for (auto line : c->selectionController->GetSelectedSet()) {
            if (line->Comment) continue;
            auto cleaned = jart::remove_inline_comments(line->Text.get());
            if (cleaned != line->Text.get()) {
                line->Text = cleaned;
                changed = true;
            }
        }
        if (changed) c->ass->Commit(LABEL, AssFile::COMMIT_DIAG_TEXT);
    }
};

'''.replace('LABEL',wx_utf8('Удалить комментарии')).replace('HELP',wx_utf8('Удалить комментарии в фигурных скобках, сохранив ASS-теги'))

def patch(root):
    edit = root/'src/command/edit.cpp'
    toolbar = root/'src/libresrc/default_toolbar.json'
    box = root/'src/subs_edit_box.cpp'
    header = root/'src/command/jart_remove_inline_comments.h'
    paths = [edit, toolbar, box]
    old = {p:p.read_text(encoding='utf-8') for p in paths}
    if header.exists() or any('edit/jart/remove_comments' in s for s in old.values()):
        raise ValueError('Patch already present or conflicting files exist; no changes made.')
    e = once(old[edit], '#include "command.h"', '#include "command.h"\n#include "jart_remove_inline_comments.h"')
    e = once(e, 'struct edit_line_delete final : public validate_sel_nonempty {', CMD+'struct edit_line_delete final : public validate_sel_nonempty {')
    e = once(e, 'reg(std::make_unique<edit_line_delete>());', 'reg(std::make_unique<edit_line_delete>());\n\t\treg(std::make_unique<jart_remove_comments>());')
    # Insert next to the spell checker in the main toolbar.
    t = once(old[toolbar], '"subtitle/spellcheck",', '"subtitle/spellcheck",\n\t\t"edit/jart/remove_comments",')
    # Insert next to the existing formatting buttons above the text editor.
    b = once(old[box], 'MakeButton("edit/color/shadow");', 'MakeButton("edit/color/shadow");\n\tMakeButton("edit/jart/remove_comments");')
    import json
    assert 'edit/jart/remove_comments' in json.loads(t)['main']
    # Check all source anchors and JSON before writing anything.
    for p,s in [(edit,e),(toolbar,t),(box,b)]:
        p.write_text(s,encoding='utf-8')
    header.write_bytes((HERE/header.name).read_bytes())
    print('Patched three source files and added one header. Build Aegisub from source; this is not a binary installer.')

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source_root', type=Path)
    args=p.parse_args()
    patch(args.source_root.resolve())

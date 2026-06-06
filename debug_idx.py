with open('ui/dialogs.py', 'r', encoding='utf-8') as f:
    content = f.read()

idx = content.find('def _on_accept(self):')
idx2 = content.find('    def _build_print_lines(self, data):')

print('_on_accept at char', idx)
print('_build_print_lines at char', idx2)

# Show exact characters around key positions
print('chars before _on_accept (80-120):')
for i, c in enumerate(content[idx-20:idx+5]):
    print(f'  [{idx-20+i}] {repr(c)}')

print('chars at _build_print_lines (80-120):')
for i, c in enumerate(content[idx2:idx2+30]):
    print(f'  [{idx2+i}] {repr(c)}')
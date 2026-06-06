with open('ui/dialogs.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Find the exact text of _on_accept
idx = content.find('def _on_accept(self):')
# Find where _build_print_lines starts
idx2 = content.find('def _build_print_lines', idx)
print('Found _on_accept at', idx, '_build_print_lines at', idx2)

with open('ui/accept_block.txt', 'w', encoding='utf-8') as f:
    f.write(content[idx:idx2])
print('written')
print(content[idx:idx2].encode('utf-8', errors='replace')[:500])
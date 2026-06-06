with open('ui/dialogs.py', 'r', encoding='utf-8') as f:
    content = f.read()
idx = content.find('def _on_accept')
with open('ui/_on_accept.txt', 'w', encoding='utf-8') as f:
    f.write(content[idx:idx+1000])
print('done')
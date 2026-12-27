"""Registra a cópia atual como aplicativo do usuário, sem início automático."""
import os
from pathlib import Path

root = Path(__file__).resolve().parents[1]
if any(ch in str(root) for ch in '\n\r"`$%\\'):
    raise SystemExit('Escolha uma pasta sem caracteres especiais de execução.')
folder = Path(os.environ.get('XDG_DATA_HOME') or Path.home()/'.local/share')/'applications'
folder.mkdir(parents=True, exist_ok=True)
path = folder/'sagi-companion.desktop'
try:
    with path.open('x', encoding='utf-8') as f:
        f.write(f'''[Desktop Entry]
Type=Application
Name=Sagi
Comment=Companhia local do Projeto Sagitário
Exec=/usr/bin/python3 -I -B "{root}/desktop.py"
Icon={root}/arte/04-avatar-geometrico.svg
Terminal=false
Categories=Utility;
''')
except FileExistsError:
    raise SystemExit('O atalho já existe; nenhum arquivo foi substituído.')
print('Atalho criado. Procure Sagi em Aplicativos.')

import openpyxl
import zipfile
import struct
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

def decompress_stream(r):
    if len(r) == 0 or r[0] != 0x01:
        return b''
    offset = 1
    decompressed = bytearray()
    while offset < len(r):
        if offset + 2 > len(r):
            break
        header = struct.unpack_from('<H', r, offset)[0]
        offset += 2
        chunk_size = (header & 0x0FFF) + 3
        chunk_flag = (header >> 15) & 0x01
        chunk_end = offset + chunk_size - 2
        
        if chunk_flag == 0:
            decompressed.extend(r[offset:chunk_end])
            offset = chunk_end
            continue
            
        while offset < chunk_end and offset < len(r):
            flag_byte = r[offset]
            offset += 1
            for bit in range(8):
                if offset >= chunk_end or offset >= len(r):
                    break
                if (flag_byte >> bit) & 1:
                    token = struct.unpack_from('<H', r, offset)[0]
                    offset += 2
                    curr = len(decompressed) % 4096
                    nbits = max(4, (curr - 1).bit_length()) if curr > 0 else 4
                    mask = (1 << (16 - nbits)) - 1
                    length = (token & mask) + 3
                    copy_offset = (token >> (16 - nbits)) + 1
                    copy_source = len(decompressed) - copy_offset
                    for i in range(length):
                        decompressed.append(decompressed[copy_source + i])
                else:
                    decompressed.append(r[offset])
                    offset += 1
    return bytes(decompressed)

def get_vba_modules(file_path):
    modules = {}
    with zipfile.ZipFile(file_path, 'r') as z:
        if 'xl/vbaProject.bin' not in z.namelist():
            return modules
        vba_bin = z.read('xl/vbaProject.bin')
        pos = 0
        while True:
            pos = vba_bin.find(b'Attribut', pos)
            if pos == -1:
                break
            sub_start = max(0, pos - 1500)
            c_pos = vba_bin.rfind(b'\x01', sub_start, pos)
            if c_pos != -1:
                try:
                    dec = decompress_stream(vba_bin[c_pos:])
                    txt = dec.decode('latin1', errors='ignore')
                    for line in txt.splitlines():
                        if line.startswith('Attribute VB_Name = '):
                            mod_name = line.split('=')[1].strip(' "\'')
                            if mod_name not in modules or len(txt) > len(modules[mod_name]):
                                modules[mod_name] = txt
                except Exception:
                    pass
            pos += 8
    return modules

def main():
    file_path = "Cópia de CÁLCULOS_MBBR-SALR-REV00a 1.xlsm"
    print(f"=== ANÁLISE COMPLETA DO ARQUIVO: {file_path} ===")
    
    wb_form = openpyxl.load_workbook(file_path, data_only=False, keep_vba=True)
    wb_val = openpyxl.load_workbook(file_path, data_only=True, keep_vba=True)
    
    print(f"\n1. RESUMO GERAL DAS ABAS ({len(wb_form.sheetnames)} abas):")
    for name in wb_form.sheetnames:
        ws_f = wb_form[name]
        print(f"  - Aba: '{name}' | Visibilidade: {ws_f.sheet_state} | Dimensões: {ws_f.max_row} lin x {ws_f.max_column} col")
        
    vba_mods = get_vba_modules(file_path)
    print(f"\n2. MÓDULOS DE CÓDIGO VBA / MACROS ({len(vba_mods)} encontrados):")
    for mod_name, code in vba_mods.items():
        print(f"  - Módulo: '{mod_name}' ({len(code)} caracteres, {len(code.splitlines())} linhas)")
        # Print sub/function names
        subs = [l.strip() for l in code.splitlines() if l.strip().startswith(('Sub ', 'Public Sub ', 'Private Sub ', 'Function ', 'Public Function '))]
        for s in subs:
            print(f"      * {s}")

    print("\n3. DETALHES DE CADA ABA:")
    for name in wb_form.sheetnames:
        ws_f = wb_form[name]
        ws_v = wb_val[name]
        print(f"\n------------------------------------------------------------")
        print(f"ABA: [{name}]")
        print(f"------------------------------------------------------------")
        for r in range(1, (ws_f.max_row or 0) + 1):
            row_items = []
            for c in range(1, (ws_f.max_column or 0) + 1):
                vf = ws_f.cell(r, c).value
                vv = ws_v.cell(r, c).value
                if vf is not None:
                    col_let = openpyxl.utils.get_column_letter(c)
                    if str(vf).startswith("="):
                        row_items.append(f"{col_let}{r}: [FÓRMULA {vf} => {vv}]")
                    else:
                        row_items.append(f"{col_let}{r}: {vf}")
            if row_items:
                print(f"Linha {r:02d}: " + " | ".join(row_items))

if __name__ == "__main__":
    main()


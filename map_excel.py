import json
import os
from pathlib import Path
import openpyxl
from openpyxl.utils import get_column_letter

EXCEL_FILE = "Cópia de CÁLCULOS_MBBR-SALR-REV00a 1.xlsm"

def find_label_for_cell(ws, row, col):
    """Attempt to find a descriptive label for a given cell (left, top, etc.)."""
    # Check cell immediately to the left
    if col > 1:
        left_val = ws.cell(row=row, column=col-1).value
        if left_val and isinstance(left_val, str) and not str(left_val).startswith('='):
            return str(left_val).strip()
    
    # Check 2 cells to the left
    if col > 2:
        left_val = ws.cell(row=row, column=col-2).value
        if left_val and isinstance(left_val, str) and not str(left_val).startswith('='):
            return str(left_val).strip()

    # Check cell directly above
    if row > 1:
        top_val = ws.cell(row=row-1, column=col).value
        if top_val and isinstance(top_val, str) and not str(top_val).startswith('='):
            return str(top_val).strip()
            
    return None

def analyze_workbook(file_path):
    print(f"[*] Carregando planilha: {file_path}")
    
    # Carrega com fórmulas
    wb_formula = openpyxl.load_workbook(file_path, data_only=False, keep_vba=True)
    # Carrega com valores calculados em cache
    try:
        wb_values = openpyxl.load_workbook(file_path, data_only=True, keep_vba=True)
    except Exception as e:
        wb_values = None
        print(f"[!] Não foi possível carregar valores calculados em cache: {e}")

    mapping = {
        "file_name": file_path,
        "sheets": [],
        "defined_names": [],
        "summary": {
            "total_sheets": len(wb_formula.sheetnames),
            "total_formulas": 0,
            "total_inputs": 0,
            "total_tables": 0
        }
    }

    # Mapear Defined Names (Nomes Definidos / Intervalos Nomeados)
    for name, def_name in wb_formula.defined_names.items():
        mapping["defined_names"].append({
            "name": name,
            "destinations": [f"{sheet}:{coord}" for sheet, coord in def_name.destinations] if def_name.destinations else str(def_name.value)
        })

    for sheet_name in wb_formula.sheetnames:
        ws_form = wb_formula[sheet_name]
        ws_val = wb_values[sheet_name] if wb_values and sheet_name in wb_values.sheetnames else None
        
        sheet_info = {
            "sheet_name": sheet_name,
            "state": ws_form.sheet_state, # 'visible', 'hidden', 'veryHidden'
            "max_row": ws_form.max_row,
            "max_column": ws_form.max_column,
            "tables": [],
            "merged_ranges": [str(r) for r in ws_form.merged_cells.ranges],
            "validations": [],
            "input_cells": [],
            "formula_cells": [],
            "header_candidates": []
        }

        # Tabelas oficiais do Excel
        for tbl in ws_form.tables.values():
            mapping["summary"]["total_tables"] += 1
            sheet_info["tables"].append({
                "table_name": tbl.name,
                "range": tbl.ref,
                "columns": [col.name for col in tbl.tableColumns]
            })

        # Validações de dados (Dropdowns / Listas)
        for dv in ws_form.data_validations.dataValidation:
            sheet_info["validations"].append({
                "type": dv.type,
                "formula1": dv.formula1,
                "formula2": dv.formula2,
                "ranges": str(dv.sqref)
            })

        # Iteração de células
        for row in range(1, (ws_form.max_row or 0) + 1):
            for col in range(1, (ws_form.max_column or 0) + 1):
                cell_form = ws_form.cell(row=row, column=col)
                val_form = cell_form.value

                if val_form is None:
                    continue

                coord = cell_form.coordinate
                cached_val = ws_val.cell(row=row, column=col).value if ws_val else None
                label = find_label_for_cell(ws_form, row, col)

                # É fórmula?
                if str(val_form).startswith("="):
                    mapping["summary"]["total_formulas"] += 1
                    sheet_info["formula_cells"].append({
                        "cell": coord,
                        "row": row,
                        "col": col,
                        "formula": str(val_form),
                        "cached_value": cached_val,
                        "label": label,
                        "number_format": cell_form.number_format
                    })
                else:
                    # É dado estático / entrada / cabeçalho
                    if isinstance(val_form, (int, float)):
                        mapping["summary"]["total_inputs"] += 1
                        sheet_info["input_cells"].append({
                            "cell": coord,
                            "row": row,
                            "col": col,
                            "value": val_form,
                            "data_type": type(val_form).__name__,
                            "label": label,
                            "number_format": cell_form.number_format
                        })
                    elif isinstance(val_form, str) and len(val_form.strip()) > 0:
                        # Se parece com cabeçalho de seção ou tabela
                        if len(val_form.strip()) < 80:
                            sheet_info["header_candidates"].append({
                                "cell": coord,
                                "row": row,
                                "col": col,
                                "text": val_form.strip()
                            })

        mapping["sheets"].append(sheet_info)

    return mapping

def generate_reports(mapping, output_json="excel_mapping.json", output_md="excel_mapping.md"):
    # Salvar JSON detalhado
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(mapping, f, indent=2, ensure_ascii=False, default=str)
    print(f"[+] Mapeamento JSON salvo em: {output_json}")

    # Gerar Relatório Markdown
    lines = []
    lines.append(f"# Mapeamento da Planilha: `{mapping['file_name']}`\n")
    lines.append(f"## Resumo Geral")
    lines.append(f"- **Total de Abas:** {mapping['summary']['total_sheets']}")
    lines.append(f"- **Total de Fórmulas:** {mapping['summary']['total_formulas']}")
    lines.append(f"- **Total de Entradas Numéricas:** {mapping['summary']['total_inputs']}")
    lines.append(f"- **Total de Tabelas Estruturadas:** {mapping['summary']['total_tables']}")
    lines.append(f"- **Intervalos Nomeados (Defined Names):** {len(mapping['defined_names'])}\n")

    if mapping['defined_names']:
        lines.append("### Intervalos Nomeados")
        for dn in mapping['defined_names']:
            lines.append(f"- **`{dn['name']}`**: `{dn['destinations']}`")
        lines.append("")

    for sheet in mapping["sheets"]:
        lines.append(f"---\n## Aba: `{sheet['sheet_name']}` ({sheet['state']})")
        lines.append(f"- **Dimensões:** Linhas 1 a {sheet['max_row']} | Colunas 1 a {sheet['max_column']}")
        lines.append(f"- **Fórmulas encontradas:** {len(sheet['formula_cells'])}")
        lines.append(f"- **Entradas numéricas encontradas:** {len(sheet['input_cells'])}")
        lines.append(f"- **Tabelas estruturadas:** {len(sheet['tables'])}")
        lines.append(f"- **Validações de dados:** {len(sheet['validations'])}")

        if sheet["tables"]:
            lines.append("\n### Tabelas Oficiais")
            for tbl in sheet["tables"]:
                lines.append(f"- **Tabela:** `{tbl['table_name']}` (Ref: `{tbl['range']}`)")
                lines.append(f"  - Colunas: {', '.join(f'`{c}`' for c in tbl['columns'])}")

        if sheet["validations"]:
            lines.append("\n### Validações de Dados / Listas")
            for v in sheet["validations"]:
                lines.append(f"- Tipo: `{v['type']}` | Range: `{v['ranges']}` | Fórmula: `{v['formula1']}`")

        if sheet["input_cells"]:
            lines.append(f"\n### Principais Células de Entrada Numéricas (Amostra de até 25 de {len(sheet['input_cells'])})")
            lines.append("| Célula | Rótulo/Contexto | Valor Atual | Tipo |")
            lines.append("| :--- | :--- | :--- | :--- |")
            for inp in sheet["input_cells"][:25]:
                label = inp['label'] or '-'
                lines.append(f"| `{inp['cell']}` | {label} | `{inp['value']}` | {inp['data_type']} |")

        if sheet["formula_cells"]:
            lines.append(f"\n### Principais Células com Fórmulas (Amostra de até 30 de {len(sheet['formula_cells'])})")
            lines.append("| Célula | Rótulo/Contexto | Fórmula | Valor em Cache |")
            lines.append("| :--- | :--- | :--- | :--- |")
            for fcell in sheet["formula_cells"][:30]:
                label = fcell['label'] or '-'
                formula_str = fcell['formula'].replace('|', '\\|')
                cached = fcell['cached_value']
                lines.append(f"| `{fcell['cell']}` | {label} | `{formula_str}` | `{cached}` |")

        lines.append("")

    with open(output_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"[+] Relatório Markdown salvo em: {output_md}")

if __name__ == "__main__":
    current_dir = Path(".")
    file_path = EXCEL_FILE
    if not os.path.exists(file_path):
        print(f"[!] Arquivo {file_path} não encontrado no diretório atual.")
        exit(1)
        
    mapping = analyze_workbook(file_path)
    generate_reports(mapping)
    
    print("\n" + "="*60)
    print(f"RESUMO DO MAPEAMENTO DE: {file_path}")
    print("="*60)
    print(f"Total de Abas: {mapping['summary']['total_sheets']}")
    for s in mapping["sheets"]:
        print(f"- Aba '{s['sheet_name']}': {s['max_row']} linhas x {s['max_column']} cols | {len(s['input_cells'])} entradas | {len(s['formula_cells'])} fórmulas | {len(s['tables'])} tabelas")
    print("="*60)

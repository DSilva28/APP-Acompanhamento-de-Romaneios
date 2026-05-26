import pandas as pd
import xlrd
import streamlit as st
from datetime import datetime, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
HORARIOS_FILE = BASE_DIR / "horarios.json"


def xldate_to_date(xldate):
    if xldate and str(xldate) not in ("", "nan", "0.0", "0"):
        try:
            return (datetime(1899, 12, 30) + timedelta(days=int(float(xldate)))).date()
        except Exception:
            return None
    return None


def parse_valor_br(v):
    if isinstance(v, str):
        try:
            return float(v.replace(".", "").replace(",", "."))
        except Exception:
            return 0.0
    try:
        return float(v) if v else 0.0
    except Exception:
        return 0.0


@st.cache_data
def load_conferencia():
    path = DATA_DIR / "Conferencia.xlsx"
    xls = pd.ExcelFile(path)

    # BASE DE DADOS
    base = xls.parse("BASE DE DADOS")
    base.columns = [str(c).strip() for c in base.columns]
    base = base.rename(columns={
        "DATA": "DATA",
        "ROMANEIOS": "ROMANEIO",
        "SEPARADOR": "SEPARADOR",
        "QUANTIDADE DE FOLHAS": "QTD_FOLHAS",
        "CONFERENTE RESPONSAVEL": "CONFERENTE",
        "ERRO NA SEPARAÇÃO": "ERRO_SEPARACAO",
        "STATUS DE CONFERENCIA": "STATUS",
    })
    base["DATA"] = pd.to_datetime(base["DATA"], errors="coerce").dt.date
    base["ROMANEIO"] = pd.to_numeric(base["ROMANEIO"], errors="coerce").fillna(0).astype(int)
    base = base.dropna(subset=["ROMANEIO"])
    base = base[base["ROMANEIO"] > 0]

    # NOTAS RETIRADAS
    notas_ret = xls.parse("NOTAS RETIRADAS")
    notas_ret.columns = [str(c).strip() for c in notas_ret.columns]
    notas_ret = notas_ret.rename(columns={
        "DATA": "DATA",
        "NOTA FISCAL": "NOTA_FISCAL",
        "CLIENTE": "CLIENTE",
        "MOTIVO": "MOTIVO",
    })
    notas_ret["DATA"] = pd.to_datetime(notas_ret["DATA"], errors="coerce").dt.date
    notas_ret = notas_ret.dropna(subset=["NOTA_FISCAL"])

    # FUNCIONARIOS — dual-table layout
    func_raw = xls.parse("FUNCIONARIOS", header=0)
    func_raw.columns = [str(c).strip() for c in func_raw.columns]

    presentes = func_raw.iloc[:, [0, 1]].dropna(subset=[func_raw.columns[0]])
    presentes.columns = ["DATA", "PRESENTES"]
    presentes["DATA"] = pd.to_datetime(presentes["DATA"], errors="coerce").dt.date
    presentes = presentes.dropna(subset=["DATA"])

    faltaram = func_raw.iloc[:, [6, 7, 8]].dropna(subset=[func_raw.columns[7]])
    faltaram.columns = ["DATA", "FUNCIONARIO", "MOTIVO"]
    faltaram["DATA"] = pd.to_datetime(faltaram["DATA"], errors="coerce").dt.date
    faltaram = faltaram.dropna(subset=["FUNCIONARIO"])

    return base, notas_ret, presentes, faltaram


@st.cache_data
def load_notas_expedidas():
    path = DATA_DIR / "NOTAS_EXPEDIDAS.xls"
    wb = xlrd.open_workbook(str(path))
    sheet = wb.sheet_by_name("NOTAS EXPEDIDAS")

    headers = [sheet.cell_value(0, c) for c in range(sheet.ncols)]
    rows = []
    for r in range(1, sheet.nrows):
        rows.append({headers[c]: sheet.cell_value(r, c) for c in range(sheet.ncols)})

    df = pd.DataFrame(rows)

    for col in ["Data Entrega Pedido", "DataMovimento", "Data Saida Entrega", "Data Conclusao Entrega"]:
        if col in df.columns:
            df[col] = df[col].apply(xldate_to_date)

    df["idRomaneio"] = pd.to_numeric(df["idRomaneio"], errors="coerce").fillna(0).astype(int)
    df["nfe"] = pd.to_numeric(df["nfe"], errors="coerce")
    df["EntregaOK"] = df["EntregaOK"].astype(str).isin(["True", "true", "1"])
    df["Valor Pedido"] = df["Valor Pedido"].apply(parse_valor_br)

    return df


def agrupar_notas_por_romaneio(notas_df):
    agg = notas_df.groupby("idRomaneio").agg(
        QTD_NOTAS=("nfe", "count"),
        QTD_ENTREGUES=("EntregaOK", "sum"),
        VALOR_TOTAL=("Valor Pedido", "sum"),
        PLACA=("placa", "first"),
        MOTORISTA=("Motorista", "first"),
        DATA_MOVIMENTO=("DataMovimento", "first"),
        DATA_SAIDA=("Data Saida Entrega", "first"),
    ).reset_index()
    return agg


def merge_dados(base, notas_df):
    agg = agrupar_notas_por_romaneio(notas_df)
    merged = base.merge(agg, left_on="ROMANEIO", right_on="idRomaneio", how="left")
    return merged


def fmt_brl(v):
    try:
        return f"R$ {float(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except Exception:
        return "R$ 0,00"

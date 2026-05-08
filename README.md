# FBR Tax Assistant Agent

A small Streamlit app that uses a local FastMCP server to read FBR tax documents from `fbr_data` and calculate sales tax for a small business.

## What It Does

- Reads local `.pdf` files from `fbr_data` with `pdfplumber`.
- Keeps the existing `.txt` sample as a fallback data source.
- Exposes MCP tools for listing tax documents, reading rules, and calculating tax.
- Calculates standard sales tax and further tax for unregistered buyers.

## Run

```powershell
python -m pip install -r requirements.txt
python main.py
```

Or run Streamlit directly:

```powershell
python -m streamlit run app.py
```

## Add FBR PDFs

Place FBR sales tax PDFs in the `fbr_data` folder. The MCP server reads every `.pdf` and `.txt` file in that folder and extracts rates from the local text.

The current sample rate data says:

- Standard sales tax: 18%
- Further tax for unregistered buyers: 4%

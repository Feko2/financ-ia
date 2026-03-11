import logging
import xml.etree.ElementTree as ET

logger = logging.getLogger(__name__)

FINANCIAL_CONCEPTS = {
    "Assets", "Liabilities", "Equity", "Revenue", "Revenues",
    "CostOfRevenue", "GrossProfit", "OperatingIncome", "NetIncome",
    "CashAndCashEquivalents", "TotalDebt", "OperatingExpenses",
    "EarningsPerShare", "ComprehensiveIncome",
    "Activos", "Pasivos", "CapitalContable", "Ingresos",
    "UtilidadNeta", "UtilidadOperacion", "CostoDeVentas",
}


class XBRLParser:
    def extract_financials(self, xml_content: str | bytes) -> dict:
        """Extract financial data from XBRL/XML filing."""
        try:
            if isinstance(xml_content, bytes):
                root = ET.fromstring(xml_content)
            else:
                root = ET.fromstring(xml_content.encode("utf-8"))

            facts = {}
            for elem in root.iter():
                tag = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag

                if any(concept.lower() in tag.lower() for concept in FINANCIAL_CONCEPTS):
                    context_ref = elem.get("contextRef", "")
                    unit_ref = elem.get("unitRef", "")
                    value = elem.text

                    if value and value.strip():
                        try:
                            numeric_value = float(value.replace(",", ""))
                            facts[tag] = {
                                "value": numeric_value,
                                "context": context_ref,
                                "unit": unit_ref,
                            }
                        except ValueError:
                            facts[tag] = {"value": value.strip(), "context": context_ref}

            return facts
        except ET.ParseError as e:
            logger.error(f"XBRL parsing failed: {e}")
            raise

    def to_text_summary(self, financials: dict) -> str:
        """Convert extracted financials to a text summary for NLP processing."""
        lines = ["Financial Report Summary:", ""]
        for concept, data in sorted(financials.items()):
            value = data["value"]
            if isinstance(value, float):
                lines.append(f"  {concept}: {value:,.2f}")
            else:
                lines.append(f"  {concept}: {value}")
        return "\n".join(lines)

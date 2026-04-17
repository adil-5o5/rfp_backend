import json
from typing import List, Dict
import statistics


class PricingAgent:
    """Generates baseline, competitive, and premium pricing scenarios.
    Uses configurable rate cards and provides per-requirement breakdown and sensitivity analysis."""

    def __init__(self, catalogue_path: str = "data/vortex_catalogue.json", rate_per_hour: float = 120.0, productivity_factor: float = 0.8):
        self.rate = rate_per_hour
        self.productivity = productivity_factor
        try:
            with open(catalogue_path, "r") as f:
                self.catalogue = {item['item_name']: item for item in json.load(f)}
        except Exception:
            self.catalogue = {}

    def _estimate_hours(self, text: str) -> int:
        words = len(text.split())
        # improved heuristic: base 40h + 10h per 100 words scaled by productivity
        base = 40
        extra = (words // 100) * 10
        hours = int((base + extra) * self.productivity)
        return max(8, hours)

    def estimate(self, requirements: List[Dict], technical_mappings: List[Dict] = None) -> Dict:
        line_items = []
        hours_list = []
        
        # Create a mapping lookup (requirement_id -> first mapped service)
        service_lookup = {}
        if technical_mappings:
            for m in technical_mappings:
                if m.get('services'):
                    service_lookup[m['requirement_id']] = m['services'][0]

        for req in requirements:
            req_id = req.get('id', '')
            text = req.get('text', '')
            hours = self._estimate_hours(text)
            
            # Lookup price from catalogue
            mapped_service = service_lookup.get(req_id)
            item = self.catalogue.get(mapped_service)
            
            if item:
                # If it's a product, use standard rate. If it's a service (like support/migration), use as base or add hours.
                # For this implementation, we prioritize the standard_rate from the catalogue.
                cost = item['standard_rate']
                notes = f"Catalogue Item: {item['item_name']} ({item['unit']})"
            else:
                cost = round(hours * self.rate, 2)
                notes = "Estimated based on professional services hourly rate."

            hours_list.append(hours)
            line_items.append({
                "requirement_id": mapped_service or req_id[:30],
                "hours": hours,
                "cost": cost,
                "notes": notes,
            })

        total_hours = sum(hours_list)
        baseline = sum(item['cost'] for item in line_items)
        competitive = round(baseline * 0.92, 2)
        premium = round(baseline * 1.25, 2)

        return {
            "line_items": line_items,
            "total_hours": total_hours,
            "scenarios": {
                "baseline": baseline,
                "competitive": competitive,
                "premium": premium,
            },
            "rate_per_hour": self.rate,
        }

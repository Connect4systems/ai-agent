"""Permission-filtered lexical Item suggestions, computed fresh for every review."""

import json
import re

import frappe


def search_terms(text):
	text = str(text or "")[:2000].lower()
	words = list(dict.fromkeys(re.findall(r"[^\W_]+(?:[-_][^\W_]+)*", text)))
	references = [word for word in words if any(c.isdigit() for c in word) and any(c.isalpha() for c in word)]
	stop = {"the", "and", "with", "for", "from", "area", "quoted", "as", "archi", "touch", "type", "of", "on"}
	keywords = [
		word
		for word in words
		if len(word) > 2 and word not in stop and word not in references and not word.isdigit()
	]
	return references[:8], keywords[:12]


def rank_candidate(item, references, keywords):
	code = str(item.get("name", "")).lower()
	name = str(item.get("item_name", "")).lower()
	description = re.sub(r"<[^>]*>", " ", str(item.get("description") or "")).lower()
	combined = f"{code} {name} {description}"
	matched_refs = [ref for ref in references if re.search(r"(?<!\w)" + re.escape(ref) + r"(?!\w)", combined)]
	matched_words = [
		word for word in keywords if re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)", combined)
	]
	score = sum(100 if ref == code else 50 for ref in matched_refs)
	score += sum(8 if word in name else 2 for word in matched_words)
	reason = (
		("Reference found: " + ", ".join(matched_refs))
		if matched_refs
		else ("Similar wording: " + ", ".join(matched_words))
	)
	return score, reason + ". Verify dimensions, material and finish."


def find_candidates(text):
	if not frappe.has_permission("Item", "read"):
		return []
	references, keywords = search_terms(text)
	pool = {}
	# Search references separately so broad product terms cannot crowd out a code match.
	for terms in (references, keywords):
		if not terms:
			continue
		filters = [
			[field, "like", f"%{term}%"]
			for term in terms
			for field in ("item_code", "item_name", "description")
		]
		items = frappe.get_list(
			"Item",
			filters={"disabled": 0, "has_variants": 0, "is_sales_item": 1},
			or_filters=filters,
			fields=["name", "item_name", "description", "stock_uom"],
			order_by="name asc",
			limit_page_length=100,
		)
		for item in items:
			pool[item["name"]] = dict(item)
	ranked = []
	for item in pool.values():
		score, reason = rank_candidate(item, references, keywords)
		if score:
			item["match_reason"] = reason
			ranked.append((score, item))
	ranked.sort(key=lambda value: (-value[0], value[1]["name"]))
	return [item for _, item in ranked[:5]]


@frappe.whitelist()
def review(name):
	from ai_agent.feature_flags import require_quotation_ai
	from ai_agent.quotation import quotation

	require_quotation_ai()
	analysis = frappe.get_doc("AI Attachment Analysis", name)
	analysis.check_permission("read")
	quotation(analysis.quotation)
	rows = json.loads(analysis.result_json or "[]")
	for row in rows:
		row["candidates"] = find_candidates(row.get("description", ""))
	return {"status": analysis.status, "rows": rows}

import json
import re
from datetime import datetime

from odoo import http
from odoo.http import request


class PropertyApi(http.Controller):

    # Fields exposed in list/form/search/kanban/graph/pivot views (filter whitelist)
    _VIEW_FILTER_FIELDS = frozenset({
        "ref", "name", "state", "active", "property_type_id", "owner_id", "tag_ids",
        "postcode", "bedrooms", "living_area", "facades", "garage", "garden",
        "garden_orientation", "date_availability", "expected_selling_date",
        "expected_price", "best_offer", "selling_price", "diff_price",
        "salesperson_id", "partner_id", "description", "total_area", "is_late",
        "garden_area", "owner_address", "owner_phone",
    })

    _GLOBAL_SEARCH_FIELDS = ("name", "ref", "description", "postcode")

    _RESERVED_QUERY_PARAMS = frozenset({
        "q", "limit", "offset", "order",
    })

    _ORDER_TOKEN_RE = re.compile(
        r"^([a-zA-Z_][a-zA-Z0-9_]*)(\s+(asc|desc))?$",
        re.IGNORECASE,
    )

    _BOOL_TRUE = frozenset(("1", "true", "yes", "y", "on"))
    _BOOL_FALSE = frozenset(("0", "false", "no", "n", "off"))

    # ─────────────────────────────────────────────────────────────
    # HELPERS
    # ─────────────────────────────────────────────────────────────

    def _json_response(self, data, status=200):
        return request.make_response(
            json.dumps(data, default=str),
            headers=[("Content-Type", "application/json")],
            status=status,
        )

    def _m2o(self, field):
        return {"id": field.id, "name": field.name} if field else None

    def _serialize(self, r):
        return {
            # ── Identification ──────────────────────────────────
            "id":                   r.id,
            "ref":                  r.ref or None,
            "name":                 r.name,
            "state":                r.state,
            "active":               r.active,

            # ── Classification ──────────────────────────────────
            "property_type_id":     self._m2o(r.property_type_id),
            "tag_ids":              [{"id": t.id, "name": t.name, "color": t.color}
                                     for t in r.tag_ids],

            # ── Location ────────────────────────────────────────
            "postcode":             r.postcode or None,
            "owner_address":        r.owner_address or None,

            # ── Owner / People ───────────────────────────────────
            "owner_id":             self._m2o(r.owner_id),
            "owner_phone":          r.owner_phone or None,
            "salesperson_id":       self._m2o(r.salesperson_id),
            "partner_id":           self._m2o(r.partner_id),     # buyer

            # ── Dates ────────────────────────────────────────────
            "date_availability":    str(r.date_availability)      if r.date_availability      else None,
            "expected_selling_date": str(r.expected_selling_date) if r.expected_selling_date  else None,

            # ── Pricing ──────────────────────────────────────────
            "expected_price":       r.expected_price,
            "best_offer":           r.best_offer,
            "selling_price":        r.selling_price,
            "diff_price":           r.diff_price,

            # ── Physical ─────────────────────────────────────────
            "bedrooms":             r.bedrooms,
            "living_area":          r.living_area,
            "facades":              r.facades,
            "garage":               r.garage,
            "garden":               r.garden,
            "garden_area":          r.garden_area   if r.garden else None,
            "garden_orientation":   r.garden_orientation if r.garden else None,
            "total_area":           r.total_area,

            # ── Description / Flags ──────────────────────────────
            "description":          r.description or None,
            "is_late":              r.is_late,

            # ── Related counts ───────────────────────────────────
            "sale_order_count":     r.sale_order_count,
            "invoice_count":        r.invoice_count,
        }

    def _writable_vals(self, data):
        """Extract only writable fields from incoming JSON."""
        allowed = [
            "name", "ref", "description", "postcode",
            "owner_address", "owner_phone",
            "bedrooms", "living_area", "facades",
            "garage", "garden", "garden_area", "garden_orientation",
            "expected_price", "selling_price",
            "date_availability", "expected_selling_date",
            "property_type_id",   # send as int (id)
            "owner_id",           # send as int (id)
            "salesperson_id",     # send as int (id)
            "partner_id",         # send as int (id)
        ]
        return {k: data[k] for k in allowed if k in data and data[k] is not None}

    # ─────────────────────────────────────────────────────────────
    # Dynamic domain builder for GET /v1/properties
    # ─────────────────────────────────────────────────────────────

    def _property_model(self):
        return request.env["real_estate_management.property"].sudo()

    def _get_filterable_fields(self, model):
        """Return {name: field} for fields safe to use in search domains."""
        result = {}
        for name in self._VIEW_FILTER_FIELDS:
            field = model._fields.get(name)
            if not field or not self._is_field_searchable(field):
                continue
            result[name] = field
        return result

    def _is_field_searchable(self, field):
        if field.type in ("one2many", "binary", "html", "properties", "json", "reference"):
            return False
        if field.compute and not field.store:
            return False
        return True

    def _parse_bool(self, value):
        normalized = str(value).strip().lower()
        if normalized in self._BOOL_TRUE:
            return True
        if normalized in self._BOOL_FALSE:
            return False
        raise ValueError(f"invalid boolean value '{value}'")

    def _parse_int(self, value, label):
        try:
            return int(value)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"invalid integer for {label}: '{value}'") from exc

    def _parse_float(self, value, label):
        try:
            return float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"invalid number for {label}: '{value}'") from exc

    def _parse_date(self, value, label):
        value = str(value).strip()
        try:
            return datetime.strptime(value, "%Y-%m-%d").date()
        except ValueError as exc:
            raise ValueError(
                f"invalid date for {label}: '{value}' (use YYYY-MM-DD)"
            ) from exc

    def _selection_keys(self, field):
        selection = (
            field.selection(request.env)
            if callable(field.selection)
            else (field.selection or [])
        )
        return {item[0] for item in selection}

    def _coerce_value(self, field, raw_value, label):
        if raw_value is None or str(raw_value).strip() == "":
            return None

        ftype = field.type
        if ftype == "boolean":
            return self._parse_bool(raw_value)
        if ftype in ("integer",):
            return self._parse_int(raw_value, label)
        if ftype in ("float", "monetary"):
            return self._parse_float(raw_value, label)
        if ftype == "date":
            return self._parse_date(raw_value, label)
        if ftype == "datetime":
            value = str(raw_value).strip()
            for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
                try:
                    return datetime.strptime(value, fmt)
                except ValueError:
                    continue
            raise ValueError(f"invalid datetime for {label}: '{raw_value}'")
        if ftype == "selection":
            key = str(raw_value).strip()
            selection_keys = self._selection_keys(field)
            if key not in selection_keys:
                raise ValueError(
                    f"invalid selection for {label}: '{key}' "
                    f"(allowed: {', '.join(sorted(selection_keys))})"
                )
            return key
        if ftype == "many2one":
            return self._parse_int(raw_value, label)
        if ftype == "many2many":
            ids = []
            for part in str(raw_value).split(","):
                part = part.strip()
                if part:
                    ids.append(self._parse_int(part, label))
            if not ids:
                raise ValueError(f"invalid many2many value for {label}: '{raw_value}'")
            return ids
        # char, text
        return str(raw_value).strip()

    def _domain_operator_for_field(self, field, value):
        ftype = field.type
        if ftype in ("char", "text"):
            return ("ilike", value)
        if ftype == "many2many":
            return ("in", value)
        return ("=", value)

    def _append_range_domain(self, domain, field_name, operator, raw_value, filters_applied):
        value = self._coerce_value(
            self._property_model()._fields[field_name],
            raw_value,
            f"{'min' if operator == '>=' else 'max'}_{field_name}",
        )
        domain.append((field_name, operator, value))
        key = f"{'min' if operator == '>=' else 'max'}_{field_name}"
        filters_applied[key] = value

    def _build_global_search_domain(self, model, query):
        query = query.strip()
        if not query:
            return [], {}
        filterable = self._get_filterable_fields(model)
        leaf_fields = [f for f in self._GLOBAL_SEARCH_FIELDS if f in filterable]
        if not leaf_fields:
            return [], {}

        domain = []
        for idx, fname in enumerate(leaf_fields):
            if idx:
                domain.insert(0, "|")
            domain.append((fname, "ilike", query))
        return domain, {"q": query}

    def _validate_order(self, order_string, allowed_field_names):
        if not order_string or not str(order_string).strip():
            return "id desc"

        order_string = str(order_string).strip()
        if ";" in order_string or "--" in order_string:
            raise ValueError("unsafe characters in order parameter")

        parts = []
        for token in order_string.split(","):
            token = token.strip()
            if not token:
                continue
            match = self._ORDER_TOKEN_RE.match(token)
            if not match:
                raise ValueError(f"invalid order token: '{token}'")
            field_name, direction = match.group(1), (match.group(2) or "asc").lower()
            if field_name not in allowed_field_names:
                raise ValueError(f"cannot order by unknown field: '{field_name}'")
            parts.append(f"{field_name} {direction}")

        if not parts:
            raise ValueError("order parameter is empty")
        return ", ".join(parts)

    def _build_domain_from_query(self, model, args):
        """
        Build Odoo domain + filters dict from query string parameters.

        Supported patterns:
        - field=value              → type-aware operator (=, ilike, in, ...)
        - min_<field>=x            → (field, '>=', x)
        - max_<field>=x            → (field, '<=', x)
        - q=text                   → OR ilike on name/ref/description/postcode
        """
        filterable = self._get_filterable_fields(model)
        domain = []
        filters_applied = {}
        errors = []

        # 1) Global text search
        q = args.get("q")
        if q:
            q_domain, q_filters = self._build_global_search_domain(model, q)
            domain.extend(q_domain)
            filters_applied.update(q_filters)

        # 2) Range filters: min_<field> / max_<field>
        for key in list(args.keys()):
            if key.startswith("min_"):
                field_name = key[4:]
            elif key.startswith("max_"):
                field_name = key[4:]
            else:
                continue

            if field_name not in filterable:
                continue

            field = filterable[field_name]
            if field.type not in ("integer", "float", "monetary", "date", "datetime"):
                errors.append(
                    f"range filter not supported for field '{field_name}' ({field.type})"
                )
                continue

            try:
                operator = ">=" if key.startswith("min_") else "<="
                self._append_range_domain(
                    domain, field_name, operator, args.get(key), filters_applied
                )
            except ValueError as exc:
                errors.append(str(exc))

        # 3) Direct field filters
        for key in args.keys():
            if key in self._RESERVED_QUERY_PARAMS:
                continue
            if key.startswith("min_") or key.startswith("max_"):
                continue
            if key not in filterable:
                # Unknown params are ignored safely
                continue

            raw_value = args.get(key)
            if raw_value is None or str(raw_value).strip() == "":
                continue

            field = filterable[key]
            try:
                value = self._coerce_value(field, raw_value, key)
                if value is None:
                    continue
                operator, coerced = self._domain_operator_for_field(field, value)
                domain.append((key, operator, coerced))
                filters_applied[key] = coerced
            except ValueError as exc:
                errors.append(str(exc))

        return domain, filters_applied, errors

    def _parse_pagination(self, args):
        try:
            limit = int(args.get("limit", 80))
            offset = int(args.get("offset", 0))
        except (TypeError, ValueError) as exc:
            raise ValueError("limit and offset must be integers") from exc

        if limit < 1 or limit > 500:
            raise ValueError("limit must be between 1 and 500")
        if offset < 0:
            raise ValueError("offset must be >= 0")
        return limit, offset

    # ─────────────────────────────────────────────────────────────
    # GET  /api/test
    # ─────────────────────────────────────────────────────────────
    @http.route("/api/test", methods=["GET"], auth="public", type="http", csrf=False)
    def test_endpoint(self):
        return self._json_response({"success": True, "message": "OK"})

    # ─────────────────────────────────────────────────────────────
    # GET  /v1/property          — list all
    # ─────────────────────────────────────────────────────────────
    @http.route("/v1/property", type="http", auth="public", methods=["GET"], csrf=False)
    def list_properties(self):
        try:
            records = request.env["real_estate_management.property"].sudo().search([])
            return self._json_response({
                "success": True,
                "count":   len(records),
                "data":    [self._serialize(r) for r in records],
            })
        except Exception as e:
            return self._json_response({"success": False, "message": str(e)}, status=500)

    # ─────────────────────────────────────────────────────────────
    # GET  /v1/properties  — dynamic filters for all searchable view fields
    #
    # Any filterable model field can be passed directly, e.g. state=pending
    # Numeric/date ranges: min_expected_price, max_living_area, min_date_availability
    # Global search: q=keyword (name, ref, description, postcode)
    # Pagination: limit, offset | Sorting: order=expected_price desc
    # ─────────────────────────────────────────────────────────────
    @http.route("/v1/properties", type="http", auth="public", methods=["GET"], csrf=False)
    def get_property_list(self):
        try:
            model = self._property_model()
            args = request.httprequest.args

            domain, filters_applied, errors = self._build_domain_from_query(model, args)
            if errors:
                return self._json_response(
                    {
                        "success": False,
                        "message": "Invalid filter parameters",
                        "errors": errors,
                    },
                    status=400,
                )

            try:
                limit, offset = self._parse_pagination(args)
            except ValueError as exc:
                return self._json_response(
                    {"success": False, "message": str(exc)},
                    status=400,
                )

            orderable = set(self._get_filterable_fields(model).keys()) | {"id"}
            try:
                order = self._validate_order(args.get("order"), orderable)
            except ValueError as exc:
                return self._json_response(
                    {"success": False, "message": str(exc)},
                    status=400,
                )

            records = model.search(domain, limit=limit, offset=offset, order=order)

            return self._json_response({
                "success": True,
                "count": len(records),
                "domain": domain,
                "filters": filters_applied,
                "order": order,
                "limit": limit,
                "offset": offset,
                "data": [self._serialize(r) for r in records],
            })
        except Exception as e:
            return self._json_response({"success": False, "message": str(e)}, status=500)

    # ─────────────────────────────────────────────────────────────
    # GET  /v1/property/<id>     — get one
    # ─────────────────────────────────────────────────────────────
    @http.route("/v1/property/<int:property_id>", type="http", auth="public",
                methods=["GET"], csrf=False)
    def get_property(self, property_id):
        try:
            record = request.env["real_estate_management.property"].sudo().browse(property_id)
            if not record.exists():
                return self._json_response({"success": False, "message": "Not found"}, status=404)
            return self._json_response({"success": True, "data": self._serialize(record)})
        except Exception as e:
            return self._json_response({"success": False, "message": str(e)}, status=500)

    # ─────────────────────────────────────────────────────────────
    # POST /v1/property          — create
    # ─────────────────────────────────────────────────────────────
    @http.route("/v1/property", type="http", auth="public", methods=["POST"], csrf=False)
    def create_property(self):
        try:
            data = json.loads(request.httprequest.data or "{}")

            if not data.get("name"):
                return self._json_response(
                    {"success": False, "message": "name is required"}, status=400
                )

            vals = self._writable_vals(data)

            if "tag_ids" in data and isinstance(data["tag_ids"], list):
                vals["tag_ids"] = [(6, 0, data["tag_ids"])]

            record = request.env["real_estate_management.property"].sudo().create(vals)
            return self._json_response({"success": True, "data": self._serialize(record)},
                                       status=201)
        except Exception as e:
            return self._json_response({"success": False, "message": str(e)}, status=500)

    # ─────────────────────────────────────────────────────────────
    # PUT  /v1/property/<id>     — full update
    # ─────────────────────────────────────────────────────────────
    @http.route("/v1/property/<int:property_id>", type="http", auth="public",
                methods=["PUT"], csrf=False)
    def update_property(self, property_id):
        try:
            record = request.env["real_estate_management.property"].sudo().browse(property_id)
            if not record.exists():
                return self._json_response({"success": False, "message": "Not found"}, status=404)

            data = json.loads(request.httprequest.data or "{}")
            vals = self._writable_vals(data)

            if "tag_ids" in data and isinstance(data["tag_ids"], list):
                vals["tag_ids"] = [(6, 0, data["tag_ids"])]

            record.write(vals)
            return self._json_response({"success": True, "data": self._serialize(record)})
        except Exception as e:
            return self._json_response({"success": False, "message": str(e)}, status=500)

    # ─────────────────────────────────────────────────────────────
    # PATCH /v1/property/<id>    — partial update
    # ─────────────────────────────────────────────────────────────
    @http.route("/v1/property/<int:property_id>", type="http", auth="public",
                methods=["PATCH"], csrf=False)
    def patch_property(self, property_id):
        try:
            record = request.env["real_estate_management.property"].sudo().browse(property_id)
            if not record.exists():
                return self._json_response({"success": False, "message": "Not found"}, status=404)

            data = json.loads(request.httprequest.data or "{}")
            vals = self._writable_vals(data)

            if "tag_ids" in data and isinstance(data["tag_ids"], list):
                vals["tag_ids"] = [(6, 0, data["tag_ids"])]

            if not vals:
                return self._json_response(
                    {"success": False, "message": "No valid fields provided"}, status=400
                )

            record.write(vals)
            return self._json_response({"success": True, "data": self._serialize(record)})
        except Exception as e:
            return self._json_response({"success": False, "message": str(e)}, status=500)

    # ─────────────────────────────────────────────────────────────
    # DELETE /v1/property/<id>   — delete
    # ─────────────────────────────────────────────────────────────
    @http.route("/v1/property/<int:property_id>", type="http", auth="public",
                methods=["DELETE"], csrf=False)
    def delete_property(self, property_id):
        try:
            record = request.env["real_estate_management.property"].sudo().browse(property_id)
            if not record.exists():
                return self._json_response({"success": False, "message": "Not found"}, status=404)
            record.unlink()
            return self._json_response({"success": True, "message": "Deleted successfully"})
        except Exception as e:
            return self._json_response({"success": False, "message": str(e)}, status=500)

    # ─────────────────────────────────────────────────────────────
    # GET  /v1/property/<id>/offers   — list offers for a property
    # ─────────────────────────────────────────────────────────────
    @http.route("/v1/property/<int:property_id>/offers", type="http", auth="public",
                methods=["GET"], csrf=False)
    def list_offers(self, property_id):
        try:
            record = request.env["real_estate_management.property"].sudo().browse(property_id)
            if not record.exists():
                return self._json_response({"success": False, "message": "Not found"}, status=404)
            offers = [{
                "id":            o.id,
                "price":         o.price,
                "partner_id":    self._m2o(o.partner_id),
                "validity":      o.validity,
                "date_deadline": str(o.date_deadline) if o.date_deadline else None,
                "status":        o.status,
            } for o in record.offer_ids]
            return self._json_response({"success": True, "count": len(offers), "data": offers})
        except Exception as e:
            return self._json_response({"success": False, "message": str(e)}, status=500)
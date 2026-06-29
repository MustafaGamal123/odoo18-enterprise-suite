/** @odoo-module **/
/**
 * OWL Client Action — Custom Property List View
 * =============================================
 * This file defines a custom front-end screen using the OWL framework.
 *
 * Flow:
 *   1. Odoo loads this file from web.assets_backend (see __manifest__.py).
 *   2. The class is registered in the "actions" registry with a unique tag.
 *   3. When the user opens the menu, Odoo reads ir.actions.client (XML)
 *      and mounts this component because the XML tag matches the registry key.
 *
 * Video reference: OWL Client Actions (Muhammad Nasser — Odoo 18 Course #78)
 */

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { Layout } from "@web/search/layout";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";

/**
 * ListView — our custom OWL component.
 *
 * Every OWL component in Odoo:
 *   - extends Component
 *   - declares static template  → links to the XML file (listView.xml)
 *   - declares static components → child OWL components used in the template
 *   - declares static props      → data received from Odoo's action service
 *   - implements setup()         → like a constructor; hooks & services go here
 */
export class ListView extends Component {
    // Template name must match t-name in listView.xml
    static template = "real_estate_management.ListView";

    // Layout gives us the standard Odoo backend shell (control panel area)
    static components = { Layout };

    // Props injected by the web client when opening a client action
    static props = { ...standardActionServiceProps };

    setup() {
        /**
         * useService() — Odoo's dependency injection.
         * "orm"    → read/write data on server models (RPC calls)
         * "action" → open other Odoo actions (form view, wizard, etc.)
         */
        this.orm = useService("orm");
        this.actionService = useService("action");

        /**
         * useState() — reactive state object.
         * When we change this.state.properties, OWL re-renders the template.
         */
        this.state = useState({
            properties: [],   // list of property records from the server
            loading: true,    // show spinner while fetching
            search: "",       // simple client-side filter text
        });

        /**
         * onWillStart — async hook that runs BEFORE the first render.
         * Perfect place to load initial data from the database.
         */
        onWillStart(async () => {
            await this.loadProperties();
        });
    }

    /**
     * Control panel configuration for the Layout component.
     * display.controlPanel = {} tells Odoo to show the top bar area.
     */
    get display() {
        return {
            controlPanel: {},
        };
    }

    /**
     * Fetch properties from the server using ORM searchRead.
     * This replaces a standard list view with our own data loading logic.
     */
    async loadProperties() {
        this.state.loading = true;
        try {
            this.state.properties = await this.orm.searchRead(
                "real_estate_management.property",
                [], // domain — empty = all records
                [
                    "ref",
                    "name",
                    "state",
                    "postcode",
                    "bedrooms",
                    "living_area",
                    "expected_price",
                    "selling_price",
                    "salesperson_id",
                    "owner_id",
                ],
                { order: "id desc" }
            );
        } finally {
            this.state.loading = false;
        }
    }

    /**
     * Client-side filter: returns properties whose name/ref/postcode
     * contains the search text (case-insensitive).
     */
    get filteredProperties() {
        const query = (this.state.search || "").trim().toLowerCase();
        if (!query) {
            return this.state.properties;
        }
        return this.state.properties.filter((prop) => {
            const name = (prop.name || "").toLowerCase();
            const ref = (prop.ref || "").toLowerCase();
            const postcode = (prop.postcode || "").toLowerCase();
            return (
                name.includes(query) ||
                ref.includes(query) ||
                postcode.includes(query)
            );
        });
    }

    /**
     * Open the standard Odoo form view for one property.
     * Uses the action service instead of hard-coding a URL.
     */
    openPropertyForm(propertyId) {
        this.actionService.doAction({
            type: "ir.actions.act_window",
            name: "Property",
            res_model: "real_estate_management.property",
            res_id: propertyId,
            views: [[false, "form"]],
            target: "current",
        });
    }

    /**
     * Download Excel report for one property (reuses existing controller route).
     */
    printProperty(propertyId) {
        window.open(`/property/excel/report?ids=${propertyId}`, "_blank");
    }

    /**
     * Download Excel report for ALL currently visible (filtered) properties.
     */
    printAllVisible() {
        const ids = this.filteredProperties.map((p) => p.id).join(",");
        if (!ids) {
            return;
        }
        window.open(`/property/excel/report?ids=${ids}`, "_blank");
    }

    /**
     * Helper: format many2one field returned by searchRead.
     * searchRead returns [id, "Display Name"] for m2o fields.
     */
    formatMany2one(value) {
        return Array.isArray(value) ? value[1] : "";
    }

    /**
     * Helper: CSS badge class based on property state.
     */
    stateBadgeClass(state) {
        const map = {
            draft: "bg-secondary",
            pending: "bg-info",
            sold: "bg-success",
            closed: "bg-dark",
        };
        return map[state] || "bg-secondary";
    }
}

/**
 * REGISTER the component as a Client Action.
 *
 * The string "real_estate_management_property_list" MUST be identical to:
 *   <field name="tag">real_estate_management_property_list</field>
 * inside the ir.actions.client XML record.
 */
registry.category("actions").add("real_estate_management_property_list", ListView);

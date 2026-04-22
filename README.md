# rigel_dealer_app

Dealer-facing Odoo module that extends `design_import_core` with cabinet dimension and specification fields on Sales Order lines.

Installed on dealer Odoo instances (e.g. Prefontaine's Odoo.sh). It is a thin customer app — all XML parsing logic lives on Rigel's server inside `design_import_api`.

---

## Table of Contents

- [Overview](#overview)
- [Dependencies](#dependencies)
- [Installation](#installation)
- [What This Module Adds](#what-this-module-adds)
  - [sale.order.line Fields](#saleorderline-fields)
  - [Sales Order Views](#sales-order-views)
- [Import Flow (End-to-End)](#import-flow-end-to-end)
- [Configuration](#configuration)
- [Onboarding a New Dealer](#onboarding-a-new-dealer)
- [Development & Deployment](#development--deployment)
- [Customising Further](#customising-further)

---

## Overview

`rigel_dealer_app` is a thin extension layer. It inherits from `design_import_core` and adds the Prefontaine-specific cabinet specification fields to `sale.order.line`, which are populated automatically from the 2020 Design XML data returned by the Rigel parsing API.

**What lives here vs. in `design_import_core`:**

| Concern | Module |
|---|---|
| XML upload field + import button | `design_import_core` |
| License validation | `design_import_core` |
| API call to Rigel | `design_import_core` |
| Markup wizard | `design_import_core` |
| Settings page (API endpoint, etc.) | `design_import_core` |
| Cabinet dimension fields | **`rigel_dealer_app`** |
| Cabinet spec fields (door style, species, etc.) | **`rigel_dealer_app`** |
| SO line view columns for cabinet specs | **`rigel_dealer_app`** |

---

## Dependencies

| Module | Why |
|---|---|
| `design_import_core` | Provides the full import pipeline, license model, and `_prepare_import_line_vals` hook |
| `sale` | Extends `sale.order` and `sale.order.line` |

---

## Installation

```bash
odoo-bin -c /workspace/config/odoo.conf -d <database> -i rigel_dealer_app --stop-after-init
```

`design_import_core` and `sale` are installed automatically as dependencies.

After installation:
1. Configure the API endpoint (see [Configuration](#configuration)).
2. Create a `design_import.license` record for the dealer partner (see [Onboarding a New Dealer](#onboarding-a-new-dealer)).

---

## What This Module Adds

### `sale.order.line` Fields

All fields are read-only once the Sales Order is confirmed.

| Field | Type | Description |
|---|---|---|
| `width` | Float (6,4) | Cabinet width in inches, from `<Var Type="Dim" Name="width">` |
| `height` | Float (6,4) | Cabinet height in inches, from `<Var Type="Dim" Name="height">` |
| `depth` | Float (6,4) | Cabinet depth in inches, from `<Var Type="Dim" Name="depth">` |
| `door_style` | Char | Door style resolved from the XML feature set |
| `finish_color` | Char | Finish/paint color resolved from the XML feature set |
| `species` | Char | Wood species resolved from the XML feature set (`CodeRef = "Material"`) |
| `assembly_type` | Selection | `assembled` or `rta`; resolved from the XML feature set (`CodeRef` contains `"assembly options"`) |
| `hinge` | Char | Hinge specification from the XML `<Hinge>` element |

> **Note:** `cabinet_code` and `import_cost` are defined in `design_import_core`, not here. They are available on every instance with the core module installed.

---

### Sales Order Views

#### Order Lines Tree (inline on the SO form)

The following optional columns are added to the Sales Order line tree. They are hidden by default and can be toggled via the column visibility control (the gear icon):

| Column | Default visibility |
|---|---|
| Cabinet Code (`cabinet_code`) | **Shown** |
| W (in) | Hidden |
| H (in) | Hidden |
| D (in) | Hidden |
| Door Style | Hidden |
| Finish Color | Hidden |
| Species | Hidden |
| Assembly Type | Hidden |
| Hinge | Hidden |
| Import Cost | Hidden |

#### SO Line Form (dialog)

A **"Cabinet Specifications"** group is appended to the bottom of the SO line form dialog with all dimension and spec fields arranged in two columns.

---

## Import Flow (End-to-End)

Once `rigel_dealer_app` is installed, the full import flow is:

```
1. User opens a draft Sales Order.
2. User goes to the "2020 Design Import" tab (from design_import_core).
3. User uploads the .xml file exported from 2020 Design.
4. User clicks "Import from 2020 Design".
5. [If existing lines] Confirmation dialog: "Replace existing lines?"
6. design_import_core validates the dealer's license.
7. design_import_core POSTs the XML to {api_endpoint}/parse on Rigel's server.
8. Rigel's design_import_api validates the Bearer token, parses the XML, returns JSON.
9. design_import_core calls _prepare_import_line_vals() — rigel_dealer_app's override
   injects the dimension and spec fields into the line values.
10. sale.order.line records are created with all standard + cabinet-specific fields.
11. Markup Wizard opens — user enters markup % → price_unit is computed and written.
12. User reviews lines and confirms the Sales Order.
```

---

## Configuration

All import configuration is managed in `design_import_core`'s settings section:

**Settings → 2020 Design Import** (requires `design_import.group_manager`)

| Setting | Description |
|---|---|
| **API Endpoint** | Base URL of the Rigel parsing API. Set this before the first import. For development, point this at a local or staging Rigel instance. |
| **Auto-create Product Category** | Category for products auto-created when a `ManufCode` has no matching `product.default_code`. |
| **Default Markup %** | Pre-filled in the Markup Wizard. Users can override per import. |

**Development tip:** For local development, the API endpoint can be pointed at any running `design_import_api` instance:

```
http://localhost:8069/api/design_import/parse   ← local Rigel instance
https://staging.rigel.odoo.sh/api/design_import ← staging
https://rigel.odoo.sh/api/design_import         ← production
```

The endpoint is stored as `ir.config_parameter` key `design_import.api_endpoint` and can be updated without a module upgrade.

---

## Onboarding a New Dealer

When setting up a new dealer on this module:

1. **Create or confirm the partner record** for the dealer in Odoo (`res.partner`).

2. **Generate a license key** — any sufficiently random string works. A UUID is recommended:

   ```python
   import uuid
   print(uuid.uuid4().hex)
   ```

3. **Create a `design_import.license` record** (requires `design_import.group_manager`):
   - Go to **Design Import → Import Licenses → New**
   - Set the **Partner** to the dealer's partner record
   - Paste the generated key into **API Key**
   - Set **Active** = True
   - Set an appropriate **Expiry Date**

4. **Provide the key to the dealer** for entry into their Odoo's API configuration (if they are running their own instance), OR confirm the key is already in this instance's license record if you are managing their Odoo directly.

5. **Test a sample import** with a known-good XML file before handing off to the dealer.

---

## Development & Deployment

### Repository Structure

This module is intended to live in the dealer's Odoo repo alongside `design_import_core` (as a git submodule):

```
dealer-repo/
├── design_import_core/   ← git submodule (shared with Rigel repo)
└── rigel_dealer_app/     ← this module
```

### Updating `design_import_core`

When Rigel releases an update to `design_import_core`:

```bash
git submodule update --remote design_import_core
git add design_import_core
git commit -m "Update design_import_core to latest"
git push
```

Odoo.sh rebuilds and runs the module update automatically after the push.

### Manual Update (CLI)

```bash
odoo-bin -c /workspace/config/odoo.conf -d <database> -u rigel_dealer_app --stop-after-init
```

---

## Customising Further

`rigel_dealer_app` is itself intended to be a reference implementation. If a different dealer requires different fields:

1. Create a new module (e.g. `smithkitchen_app`) that depends on `design_import_core`.
2. Define the dealer-specific fields on `sale.order.line`.
3. Override `_prepare_import_line_vals()` on `sale.order` to map API response fields to your custom fields:

```python
class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def _prepare_import_line_vals(self, line_vals, line_data, product):
        line_vals = super()._prepare_import_line_vals(line_vals, line_data, product)
        line_vals['my_custom_field'] = line_data.get('door_style', '')
        return line_vals
```

The API response fields available in `line_data` are documented in the [`design_import_api` README](../design_import_api/README.md#success-response).

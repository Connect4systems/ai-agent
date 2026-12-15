### Ai Agent

Ai agent help system user

**Current scope: Part List AI is active. Quotation attachment AI is suspended pending approval.**
The quotation button and review actions are hidden, server actions are blocked, and queued
quotation jobs cannot call the provider. Existing quotation analyses are retained.

### Quotation document analysis (suspended)

The app adds **Read Project Attachments** to saved draft Quotations. Select up to five
PDF/PNG/JPG attachments (20 MB combined) to extract product requests and drawing references
in a background job. Review results from the resulting **AI Attachment Analysis** record,
choose existing sales Items and quantities, then apply approved rows once. Quotation pricing
and validation use ERPNext's normal methods. Native CAD files must first be exported to PDF.

A System Manager must configure **AI Agent Settings** with a vision-capable OpenAI model,
an API key, and enabled cloud processing. Selected document contents are sent to OpenAI;
the API key remains in Frappe's encrypted Password storage. No credentials belong in Git.

Allowed roles are configured in Settings. Every operation also checks the current user's
Quotation, File and Item permissions. Background jobs recheck the requesting user's access.
Analysis records are filtered by accessible Quotations, and review data can only be changed
through server-controlled workflow methods. There is no automatic Item creation in this version.

After installing/updating **only this app** on the target bench, run the target site's migrate
command and build this app's assets. This feature requires ERPNext's Quotation and Item doctypes.

Local permission/extraction checks: `python -m unittest discover -s tests -v`.
Full Frappe permission and quotation-pricing integration must also be tested on the test site.

### AI Part List attachment import

On a saved draft Part List, choose **AI Import Attachment**. Select an existing Excel
attachment (including workbooks linked through PDS Table) or upload a private `.xls`/`.xlsx`
workbook. AI suggests one workbook sheet, section ranges and column mappings; it never supplies
the imported numbers. **View AI Imports** returns to previous analyses.

On **AI Part List Analysis**, use **Review Mapping and Rows** to edit destinations, row ranges,
and column letters. Select Color Palette and optional Base Color for each included material table
in the selection controls above the mappings. These choices start blank on every review;
Part List header defaults and spreadsheet palette columns are not automatically selected.
Changing a palette clears its color, and the color picker lists only enabled colors from that
palette. Accessories and explicitly skipped sections need neither choice.
The preview reuses C4Factory's deterministic
reader and validator. Check source units manually; no unit conversions or translations are
invented. Missing required Arabic names and invalid quantities block those rows. The final
action adds only selected valid rows and saves the draft. Existing populated rows are retained;
accessories remain pending requests without Item masters. No replacement mode is provided.

**Part List AI roles** in Settings defaults to Technical, PM and System Manager, separately
from quotation roles. Parent-document and File permissions are rechecked in background jobs,
preview and import; palette/color permissions also apply. Workbook fingerprints, parent
timestamps and applied-analysis status prevent changed-source, stale-review and repeat imports.
Workbook limits come from C4Factory (10 MB, 3,000 rows and 60 columns per sheet). AI context is
bounded to samples from at most 12 sheets, so review section coverage on large workbooks.
This integration requires C4Factory; its code is imported at runtime and is not modified.

### Installation

You can install this app using the [bench](https://github.com/frappe/bench) CLI:

```bash
cd $PATH_TO_YOUR_BENCH
bench get-app $URL_OF_THIS_REPO --branch develop
bench install-app ai_agent
```

### Contributing

This app uses `pre-commit` for code formatting and linting. Please [install pre-commit](https://pre-commit.com/#installation) and enable it for this repository:

```bash
cd apps/ai_agent
pre-commit install
```

Pre-commit is configured to use the following tools for checking and formatting your code:

- ruff
- eslint
- prettier
- pyupgrade

### CI

This app can use GitHub Actions for CI. The following workflows are configured:

- CI: Installs this app and runs unit tests on every push to `develop` branch.
- Linters: Runs [Frappe Semgrep Rules](https://github.com/frappe/semgrep-rules) and [pip-audit](https://pypi.org/project/pip-audit/) on every pull request.


### License

mit

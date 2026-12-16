from flask_wtf import FlaskForm
from markupsafe import Markup
from markupsafe import Markup
from markupsafe import escape
from wtforms.widgets import ListWidget

def render_errors_list(field):
    html = []
    html.append(f'<ul id="{escape(field.id)}-helper" class="errors">')
    for error in field.errors:
        error = escape(error)
        html.append(f'<li>{error}</li>')
    html.append('</ul>')
    return html

def render_field_picocss(field, **kwargs):
    kwargs.setdefault('id', field.id)
    kwargs.setdefault('aria_invalid', 'true' if field.errors else 'false')
    kwargs.setdefault(
        'aria_describedby',
        f'{field.id}-helper' if field.errors else None,
    )

    html = []
    if field.type == 'BooleanField':
        html.extend([
            '<div class="checkbox-field">',
            str(field(**kwargs)),
            str(field.label),
            '</div>',
        ])
    elif field.type == 'FieldList':
        html.extend([field(**kwargs)])
    elif field.type == 'FormField':
        html.extend(str(render_form_fields(field.form, **kwargs)))
    else:
        html.extend([
            f'<label for="{escape(field.id)}">',
            escape(field.label.text),
        ])

        if field.flags.required:
            html.append('<span aria-hidden="true">*</span>')

        html.append('</label>')

        html.append(str(field(**kwargs)))

    if field.errors:
        html.extend(render_errors_list(field))

    return Markup(''.join(html))

def render_form_fields(form, **kwargs):
    html = ['<ul>']

    for field in form:
        if field.type == 'CSRFField':
            continue
        html.append(render_field_picocss(field, **kwargs))

    html.append('</ul>')
    return Markup(''.join(html))

def render_field_list(field, **kwargs):
    html = ['<ul>']
    for subfield in field:
        if subfield.type == 'CSRFField':
            # Skip csrf field, for sub forms
            continue
        html.append(render_field_picocss(subfield, **kwargs))
    html.append('</ul>')
    return Markup(''.join(html))

def init_app(app):
    app.jinja_env.globals['render_field_picocss'] = render_field_picocss


class DynamicListWidget(ListWidget):
    """
    ListWidget subclass that renders a FieldList with Add/Remove buttons.
    Uses the first subfield as a JS template.
    """

    def __call__(self, field, **kwargs):
        container_id = f"{field.id}-container"
        add_id = f"{field.id}-add"
        template_id = f"{field.id}-template"

        # Render existing fields
        fields_html = []
        for entry in field:
            html = [
                f'<div class="nested-field">',
                str(entry()),
            ]
            if entry.errors:
                html.extend(render_errors_list(entry))
            html.append('<button type="button" class="remove-item">Remove</button>')
            html.append('</div>')
            fields_html.append(''.join(html))
        fields_html = '\n'.join(fields_html)

        # Take first field HTML as template (or empty <input> if none)
        if len(field) > 0:
            field_html = render_field_picocss(field[0]) # Render first subfield
        else:
            field_html = '<input type="text">'

        html = f"""
        <div id="{container_id}">
        {field.label}
        
        {fields_html}
        </div>
        <button type="button" id="{add_id}">Add</button>

        <template id="{template_id}">
            <div class="nested-field">
                {field_html}
                <button type="button" class="remove-item">Remove</button>
            </div>
        </template>

        <script>
        const container = document.getElementById("{container_id}");
        const template = document.getElementById("{template_id}").content;

        function reindexItems() {{
            Array.from(container.children).forEach((child, index) => {{
                child.querySelectorAll('input, select, textarea').forEach(input => {{
                    input.name = input.name.replace(/-\\d+-/, `-${{index}}-`);
                }});
            }});
        }}

        function init_remove_events() {{
            container.querySelectorAll('.remove-item').forEach(
                function(btn) {{
                    btn.onclick = () => {{
                        btn.parentElement.remove();
                        reindexItems();
                    }};
                }}
            );
        }}

        init_remove_events();

        document.getElementById("{add_id}").addEventListener('click', () => {{
            const clone = document.importNode(template, true);
            container.appendChild(clone);
            reindexItems();
            init_remove_events();
        }});
        </script>
        """
        return Markup(html)


class DynamicListWidget:

    def __call__(self, field, **kwargs):
        container_id = f"{field.id}-container"
        template_id = f"{field.id}-template"
        add_id = f"{field.id}-add"

        entries = []

        for entry in field:
            entries.append(f"""
                <div class="nested-field">
                    {entry()}
                    <button type="button" class="remove-item">Remove</button>
                </div>
            """)

        # WTForms has already created min_entries entries.
        # Use the first entry as the HTML template.
        if len(field):
            template = str(field[0]())
        else:
            template = ""

        return Markup(f"""
            {field.label()}
            <div id="{container_id}">
                {''.join(entries)}
            </div>

            <button type="button" id="{add_id}">Add</button>

            <template id="{template_id}">
                <div class="nested-field">
                    {template}
                    <button type="button" class="remove-item">Remove</button>
                </div>
            </template>

            <script>
            (() => {{
                const container = document.getElementById("{container_id}");
                const template = document.getElementById("{template_id}");
                const add = document.getElementById("{add_id}");

                function reindex() {{
                    Array.from(container.children).forEach((child, index) => {{
                        child.querySelectorAll("select, input, textarea").forEach(el => {{
                            el.name = el.name.replace(/-\\d+$/, `-${{index}}`);
                            el.id = el.name;
                        }});
                    }});
                }}

                function bindRemove(button) {{
                    button.addEventListener("click", () => {{
                        button.parentElement.remove();
                        reindex();
                    }});
                }}

                container.querySelectorAll(".remove-item").forEach(bindRemove);

                add.addEventListener("click", () => {{
                    const clone = template.content.cloneNode(true);
                    const select = clone.querySelector("select");
                    if (select) select.selectedIndex = 0;

                    const button = clone.querySelector(".remove-item");
                    bindRemove(button);

                    container.appendChild(clone);
                    reindex();
                }});
            }})();
            </script>
        """)

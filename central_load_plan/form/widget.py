from markupsafe import Markup
from markupsafe import escape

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


class DynamicListWidget:

    def __init__(self, template):
        self.template = Markup(template)

    def __call__(self, field, **kwargs):
        container_id = f"{field.id}-container"
        template_id = f"{field.id}-template"
        add_id = f"{field.id}-add"

        entries = []

        for entry in field:
            entries.append(f"""
                <div class="nested-field">
                    {render_field_picocss(entry)}
                    <button type="button" class="remove-item">Remove</button>
                </div>
            """)

        # WTForms has already created min_entries entries.
        # Use the first entry as the HTML template.
        if len(field):
            template = str(render_field_picocss(field[0]))
        else:
            template = self.template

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
            (function() {{
                const container = document.getElementById("{container_id}");
                const template = document.getElementById("{template_id}");
                const add = document.getElementById("{add_id}");

                function reindex() {{
                    Array.from(container.children).forEach((child, index) => {{
                        child.querySelectorAll("select, input, textarea").forEach(
                            function(el) {{
                                el.name = el.name.replace(/-\\d+$/, `-${{index}}`);
                                el.id = el.name;
                            }}
                        );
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

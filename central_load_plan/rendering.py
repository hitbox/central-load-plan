import os
import textwrap

from flask import current_app
from jinja2 import Environment
from jinja2 import FileSystemLoader

def create_template_environment():
    template_dir = current_app.config.get('OUTPUT_TEMPLATE_DIR')

    if template_dir is None:
        raise ValueError('Missing OUTPUT_TEMPLATE_DIR value')

    if not os.path.isdir(template_dir):
        raise ValueError(f'{OUTPUT_TEMPLATE_DIR} is not an existing directory.')

    env = Environment(
        loader = FileSystemLoader(template_dir),
    )

    return env

def sliding_match(substr, text):
    """
    Slide along `text` looking for the best match of `substr`.
    """
    best = 0
    best_index = None
    i = 0
    while True:
        look = text[i:i+len(substr)]
        nmatch = sum(c1 == c2 for c1, c2 in zip(look, substr))
        if nmatch > best:
            best = nmatch
            best_index = i
        i += 1
        if i + len(substr) >= len(text):
            break
    return best_index

def clean_remove(substr, text):
    """
    match some `substr` in `text`, removing everything from the beginning of
    `text` to the first space after `substr`.
    """
    # TODO: replace runs of whitespace with one space?
    i = sliding_match(substr, text)
    if i:
        # find first space after substr
        i = text.find(' ', i+len(substr))
        text = text[i:].strip()
    return text

def fullv1(status, **textwrap_options):
    """
    De-duplicate the item number from the description. Look for an place on a
    newline, the text "Expiration Date:" and everything after it.
    """
    description = clean_remove(status.item, status.description)

    items = description.rpartition('Expiration Date:')
    before, expdate, after = items
    if before and expdate and after:
        before = '\n'.join(textwrap.wrap(before, **textwrap_options))
        after = '\n'.join(textwrap.wrap(expdate + after, **textwrap_options))

        if 'subsequent_indent' in textwrap_options:
            subsequent_indent = textwrap_options['subsequent_indent']
        else:
            subsequent_indent = ''

        description = before + '\n' + subsequent_indent + after

    return description

def template_from_name(name):
    env = create_template_environment()
    template = env.get_template(name)
    return template

def render(template, data, ofp_file):
    """
    Render email body text from airline specific template.
    """
    template = template_from_name(template)
    context = dict(
        textwrap = textwrap,
        clean_remove = clean_remove,
        fullv1 = fullv1,
        ofp_file = ofp_file,
    )
    context.update(data)
    return template.render(**context)

def all_template_names():
    env = rendering.create_template_environment()
    return env.list_templates()


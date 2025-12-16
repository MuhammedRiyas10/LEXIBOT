"""
Custom template filters for LexiBot
"""
from django import template
import json

register = template.Library()

@register.filter(name='pprint')
def pprint(value):
    """Pretty print JSON data"""
    if isinstance(value, (dict, list)):
        return json.dumps(value, indent=2, ensure_ascii=False)
    return str(value)

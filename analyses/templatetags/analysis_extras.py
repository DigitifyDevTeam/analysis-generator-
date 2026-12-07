from django import template

register = template.Library()


@register.filter
def nd(value):
    if value is None or value == "":
        return "n.d"
    return f"{value:.2f}"

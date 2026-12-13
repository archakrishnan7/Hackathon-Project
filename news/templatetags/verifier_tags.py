from django import template

register = template.Library()


@register.filter
def is_verifier(user):
    return (
        user.is_authenticated
        and (user.is_superuser or user.groups.filter(name="Verifier").exists())
    )

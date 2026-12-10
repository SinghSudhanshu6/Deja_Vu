from django.contrib.auth.views import LoginView


class RoleLoginView(LoginView):
    """Login page opened from the landing page as ?role=analyst or ?role=admin.
    The admin portal only lets staff accounts in; the analyst portal accepts any account."""

    def get_role(self):
        r = self.request.GET.get("role", "analyst")
        return r if r in ("analyst", "admin") else "analyst"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["role"] = self.get_role()
        return ctx

    def form_valid(self, form):
        if self.get_role() == "admin" and not form.get_user().is_staff:
            form.add_error(None, "This account does not have admin access. Use Analyst login instead.")
            return self.form_invalid(form)
        return super().form_valid(form)

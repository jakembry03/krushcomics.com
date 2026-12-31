from django import forms

from .mfa import check_code, match_new_app


def code_input(**attrs):
    return forms.TextInput(
        attrs={
            "autocomplete": "one-time-code",
            "autocapitalize": "none",
            "spellcheck": "false",
            **attrs,
        }
    )


class CodeForm(forms.Form):
    """Asks for an app code or a recovery code, and uses it up."""

    code = forms.CharField(
        label="Code",
        max_length=20,
        widget=code_input(),
    )

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_code(self):
        code = self.cleaned_data["code"]
        error = check_code(self.user, code)

        if error:
            raise forms.ValidationError(error)

        return code


class LoginCodeForm(CodeForm):
    remember = forms.BooleanField(
        label="Don't ask for a code on this browser for 30 days",
        label_suffix="",
        required=False,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["code"].widget.attrs["autofocus"] = True


class SetupForm(forms.Form):
    new_code = forms.CharField(
        label="6-digit code from the app",
        max_length=10,
        widget=code_input(inputmode="numeric"),
    )
    current_code = forms.CharField(
        label="Code from your current app, or a recovery code",
        max_length=20,
        widget=code_input(),
    )

    def __init__(self, *args, user, key, replacing, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.key = key
        self.totp = None

        if not replacing:
            del self.fields["current_code"]

    def clean_new_code(self):
        code = self.cleaned_data["new_code"]
        self.totp = match_new_app(self.key, code)

        if self.totp is None:
            raise forms.ValidationError(
                "That code didn't match. Check that your phone's time is set "
                "automatically, then try the code showing now."
            )

        return code

    def clean(self):
        cleaned = super().clean()

        # Only use up the current code once everything else is right.
        if "current_code" in self.fields and not self.errors:
            error = check_code(self.user, cleaned["current_code"])

            if error:
                self.add_error("current_code", error)

        return cleaned

"""
Validation Utilities - Flask Version
Input validation and data checking helpers
"""

import re


class Validators:
    """Input validation utilities"""

    @staticmethod
    def validate_policy_name(policy_name):
        """Validate policy name"""
        errors = []

        if not policy_name:
            errors.append('Policy name is required')
        elif not isinstance(policy_name, str):
            errors.append('Policy name must be a string')
        elif policy_name.strip() == '':
            errors.append('Policy name cannot be empty or whitespace')
        elif len(policy_name) > 100:
            errors.append('Policy name must not exceed 100 characters')
        elif not re.match(r'^[a-zA-Z0-9_\-]+$', policy_name):
            errors.append('Policy name can only contain alphanumeric characters, hyphens, and underscores')

        return {'valid': len(errors) == 0, 'errors': errors}

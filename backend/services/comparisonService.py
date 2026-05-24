"""
Policy Comparison Service - Flask Version
Handles comparison logic between multiple policies
"""

from datetime import datetime
from services.pdfParser import PDFParserService


class ComparisonService:
    """Policy comparison and difference detection"""

    @staticmethod
    def compare_policies(policies, selected_titles=None):
        """
        Compare multiple policies

        Args:
            policies: Array of policy objects { policyName, data: {...} }
            selected_titles: Optional array of specific titles to compare

        Returns:
            dict: Comparison result with differences highlighted
        """
        if not policies or len(policies) == 0:
            raise ValueError('At least one policy is required for comparison')

        valid_titles = PDFParserService.load_valid_titles()

        # Filter titles if specific ones selected
        titles_to_compare = selected_titles if selected_titles else valid_titles
        if selected_titles:
            titles_to_compare = [t for t in selected_titles if t in valid_titles]

        if not titles_to_compare:
            raise ValueError('No valid titles found for comparison')

        # Build comparison table
        comparison_data = {}
        policy_count = len(policies)

        for title in titles_to_compare:
            values = {}
            title_values = []

            # Get values for this title from each policy
            for policy in policies:
                value = policy['data'].get(title, 'N/A')
                values[policy['policyName']] = value
                title_values.append(value)

            # Check if values differ
            unique_values = list(set(title_values))
            is_different = len(unique_values) > 1 and any(v != 'N/A' for v in unique_values)

            comparison_data[title] = {
                'values': values,
                'isDifferent': is_different,
                'policyCount': policy_count,
                'uniqueValueCount': len(unique_values)
            }

        return {
            'comparisonType': 'two-way' if policy_count == 2 else 'multi-way',
            'policyCount': policy_count,
            'policyNames': [p['policyName'] for p in policies],
            'titleCount': len(titles_to_compare),
            'comparisonData': comparison_data,
            'timestamp': datetime.utcnow().isoformat() + 'Z'
        }

    @staticmethod
    def get_comparison_summary(comparison_result):
        """
        Get comparison summary (differences only)

        Returns:
            dict: Summary of differences
        """
        differences = {}
        similarities = {}

        for title, comparison in comparison_result['comparisonData'].items():
            if comparison['isDifferent']:
                differences[title] = comparison['values']
            else:
                similarities[title] = list(comparison['values'].values())[0]

        diff_percentage = round(
            (len(differences) / comparison_result['titleCount']) * 100
        ) if comparison_result['titleCount'] > 0 else 0

        return {
            'policyCount': comparison_result['policyCount'],
            'totalTitles': comparison_result['titleCount'],
            'differentTitles': len(differences),
            'sameTitles': len(similarities),
            'differences': differences,
            'similarities': similarities,
            'differencesPercentage': diff_percentage
        }

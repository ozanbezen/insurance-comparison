"""
Session-based Cache Service - Flask Version
Stores parsed policy data in session (in-memory, no DB)
"""

from datetime import datetime


class CacheService:
    """Session-based cache management"""
    
    @staticmethod
    def initialize_cache(session):
        """Initialize cache for a session"""
        if 'policies' not in session:
            session['policies'] = {}
        session.modified = True
    
    @staticmethod
    def add_policy(session, policy_name, parsed_data):
        """
        Add or update a policy in cache
        
        Args:
            session: Flask session object
            policy_name: Policy identifier
            parsed_data: Parsed policy data
            
        Returns:
            dict: Cached policy object
        """
        CacheService.initialize_cache(session)
        
        if not parsed_data or not isinstance(parsed_data, dict):
            raise ValueError('Invalid parsed data format')
        
        policy_obj = {
            'policyName': policy_name,
            'data': parsed_data,
            'uploadedAt': datetime.utcnow().isoformat() + 'Z'
        }
        
        session['policies'][policy_name] = policy_obj
        session.modified = True
        
        return policy_obj
    
    @staticmethod
    def get_policies(session):
        """
        Get all policies from cache
        
        Returns:
            list: Array of cached policies
        """
        CacheService.initialize_cache(session)
        return list(session['policies'].values())
    
    @staticmethod
    def get_policy(session, policy_name):
        """
        Get a specific policy by name
        
        Returns:
            dict: Policy object or None
        """
        CacheService.initialize_cache(session)
        return session['policies'].get(policy_name)
    
    @staticmethod
    def policy_exists(session, policy_name):
        """Check if policy exists in cache"""
        CacheService.initialize_cache(session)
        return policy_name in session['policies']
    
    @staticmethod
    def delete_policy(session, policy_name):
        """
        Delete a policy from cache

        Returns:
            bool: Success status
        """
        CacheService.initialize_cache(session)
        if policy_name in session['policies']:
            del session['policies'][policy_name]
            session.modified = True
            return True
        return False

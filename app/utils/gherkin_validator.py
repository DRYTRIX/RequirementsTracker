import re
from typing import Dict, List, Tuple, Optional
from pygments import highlight
from pygments.lexers import GherkinLexer
from pygments.formatters import HtmlFormatter

class GherkinValidator:
    """Gherkin syntax validator and highlighter"""
    
    # Gherkin keywords
    GHERKIN_KEYWORDS = [
        'Feature', 'Background', 'Scenario', 'Scenario Outline', 'Examples',
        'Given', 'When', 'Then', 'And', 'But', 'Given', 'When', 'Then'
    ]
    
    # Common step patterns
    STEP_PATTERNS = [
        r'Given\s+(.+)',
        r'When\s+(.+)',
        r'Then\s+(.+)',
        r'And\s+(.+)',
        r'But\s+(.+)'
    ]
    
    @staticmethod
    def validate_gherkin(text: str) -> Dict[str, any]:
        """Validate Gherkin syntax and return validation results"""
        errors = []
        warnings = []
        suggestions = []
        
        lines = text.split('\n')
        
        # Check for Feature keyword
        feature_found = False
        for i, line in enumerate(lines, 1):
            line = line.strip()
            if line.startswith('Feature:'):
                feature_found = True
                break
            elif line and not line.startswith('#'):
                errors.append({
                    'line': i,
                    'message': 'Gherkin should start with "Feature:" keyword',
                    'type': 'error'
                })
                break
        
        if not feature_found and text.strip():
            errors.append({
                'line': 1,
                'message': 'Missing "Feature:" keyword at the beginning',
                'type': 'error'
            })
        
        # Check for scenarios
        scenario_count = 0
        for i, line in enumerate(lines, 1):
            line = line.strip()
            if line.startswith('Scenario:'):
                scenario_count += 1
            elif line.startswith('Scenario Outline:'):
                scenario_count += 1
        
        if scenario_count == 0 and text.strip():
            warnings.append({
                'line': 1,
                'message': 'No scenarios found. Consider adding at least one scenario.',
                'type': 'warning'
            })
        
        # Check step syntax
        for i, line in enumerate(lines, 1):
            line = line.strip()
            if any(line.startswith(keyword) for keyword in ['Given', 'When', 'Then', 'And', 'But']):
                # Check if step has content
                if len(line.split(' ', 1)) < 2:
                    errors.append({
                        'line': i,
                        'message': f'Step "{line.split()[0]}" should have a description',
                        'type': 'error'
                    })
                
                # Check for common step patterns
                if line.startswith('And ') or line.startswith('But '):
                    # Check if previous line was a step
                    if i > 1:
                        prev_line = lines[i-2].strip()
                        if not any(prev_line.startswith(keyword) for keyword in ['Given', 'When', 'Then', 'And', 'But']):
                            warnings.append({
                                'line': i,
                                'message': f'"{line.split()[0]}" should follow a Given, When, or Then step',
                                'type': 'warning'
                            })
        
        # Check for Examples in Scenario Outline
        in_scenario_outline = False
        examples_found = False
        for i, line in enumerate(lines, 1):
            line = line.strip()
            if line.startswith('Scenario Outline:'):
                in_scenario_outline = True
                examples_found = False
            elif line.startswith('Examples:'):
                examples_found = True
            elif line.startswith('Scenario:'):
                in_scenario_outline = False
                examples_found = False
        
        if in_scenario_outline and not examples_found:
            warnings.append({
                'line': 1,
                'message': 'Scenario Outline should have an Examples section',
                'type': 'warning'
            })
        
        # Generate suggestions
        if scenario_count > 0:
            suggestions.append({
                'type': 'suggestion',
                'message': 'Consider adding Background section for common setup steps',
                'priority': 'low'
            })
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings,
            'suggestions': suggestions,
            'scenario_count': scenario_count,
            'feature_found': feature_found
        }
    
    @staticmethod
    def highlight_syntax(text: str) -> str:
        """Highlight Gherkin syntax using Pygments"""
        try:
            lexer = GherkinLexer()
            formatter = HtmlFormatter(style='monokai', linenos=True)
            highlighted = highlight(text, lexer, formatter)
            return highlighted
        except Exception:
            # Fallback to plain text if highlighting fails
            return f'<pre><code>{text}</code></pre>'
    
    @staticmethod
    def get_syntax_css() -> str:
        """Get CSS for syntax highlighting"""
        formatter = HtmlFormatter(style='monokai')
        return formatter.get_style_defs('.highlight')
    
    @staticmethod
    def extract_steps(text: str) -> List[Dict[str, str]]:
        """Extract steps from Gherkin text"""
        steps = []
        lines = text.split('\n')
        
        for i, line in enumerate(lines, 1):
            line = line.strip()
            for pattern in GherkinValidator.STEP_PATTERNS:
                match = re.match(pattern, line, re.IGNORECASE)
                if match:
                    keyword = line.split()[0]
                    description = match.group(1)
                    steps.append({
                        'line': i,
                        'keyword': keyword,
                        'description': description,
                        'full_text': line
                    })
                    break
        
        return steps
    
    @staticmethod
    def get_gherkin_templates() -> Dict[str, str]:
        """Get common Gherkin templates"""
        return {
            'basic_scenario': '''Feature: Basic Feature
  As a user
  I want to perform an action
  So that I can achieve a goal

  Scenario: Basic scenario
    Given I am on the homepage
    When I click the login button
    Then I should see the login form''',
            
            'scenario_outline': '''Feature: Scenario Outline Example
  As a user
  I want to test multiple scenarios
  So that I can verify different inputs

  Scenario Outline: Login with different credentials
    Given I am on the login page
    When I enter "<username>" and "<password>"
    Then I should see "<result>"

    Examples:
      | username | password | result        |
      | admin    | admin123 | dashboard     |
      | user     | user123  | dashboard     |
      | invalid  | invalid  | error message |''',
            
            'background': '''Feature: Feature with Background
  As a user
  I want to perform actions
  So that I can achieve goals

  Background:
    Given I am logged in
    And I am on the main page

  Scenario: First scenario
    When I click the first button
    Then I should see the first result

  Scenario: Second scenario
    When I click the second button
    Then I should see the second result'''
        }

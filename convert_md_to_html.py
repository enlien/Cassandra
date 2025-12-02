import os
import markdown
import glob
import re
import json

# CSS for a premium, modern look
CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600&display=swap');

    body {
        font-family: 'Inter', sans-serif;
        line-height: 1.6;
        color: #333;
        background-color: #f4f4f9;
        margin: 0;
        padding: 0;
        display: flex;
        justify-content: center;
        min-height: 100vh;
    }

    .container {
        width: 100%;
        max-width: 800px;
        background: #ffffff;
        margin: 40px 20px;
        padding: 40px 60px;
        box-shadow: 0 10px 25px rgba(0,0,0,0.05);
        border-radius: 12px;
    }

    h1, h2, h3, h4, h5, h6 {
        color: #1a1a1a;
        margin-top: 1.5em;
        margin-bottom: 0.5em;
        font-weight: 600;
    }

    h1 {
        font-size: 2.5rem;
        border-bottom: 2px solid #eaeaea;
        padding-bottom: 10px;
        margin-top: 0;
    }

    h2 { font-size: 1.75rem; }
    h3 { font-size: 1.5rem; }

    p { margin-bottom: 1.5em; }

    a {
        color: #007bff;
        text-decoration: none;
        transition: color 0.2s;
    }

    a:hover { color: #0056b3; }

    ul, ol {
        margin-bottom: 1.5em;
        padding-left: 20px;
    }

    li { margin-bottom: 0.5em; }

    code {
        background-color: #f1f1f1;
        padding: 2px 5px;
        border-radius: 4px;
        font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
        font-size: 0.9em;
        color: #d63384;
    }

    pre {
        background-color: #2d2d2d;
        color: #f8f8f2;
        padding: 20px;
        border-radius: 8px;
        overflow-x: auto;
        margin-bottom: 1.5em;
    }

    pre code {
        background-color: transparent;
        color: inherit;
        padding: 0;
    }

    blockquote {
        border-left: 4px solid #007bff;
        margin: 0 0 1.5em 0;
        padding: 10px 20px;
        background-color: #f8f9fa;
        color: #555;
        font-style: italic;
    }

    hr {
        border: 0;
        border-top: 1px solid #eaeaea;
        margin: 2em 0;
    }

    .nav-link {
        display: inline-block;
        padding: 10px 20px;
        background-color: #007bff;
        color: white !important;
        border-radius: 6px;
        text-align: center;
        margin: 20px 0;
        transition: background-color 0.2s;
    }

    .nav-link:hover {
        background-color: #0056b3;
    }

    .nav-top {
        margin-bottom: 30px;
    }

    .nav-bottom {
        margin-top: 30px;
        padding-top: 20px;
        border-top: 1px solid #eaeaea;
    }

    /* Quiz specific styles */
    .quiz-option {
        margin: 8px 0;
        padding: 10px;
        border-radius: 6px;
        transition: background-color 0.2s;
    }

    .quiz-option input[type="radio"] {
        margin-right: 10px;
        cursor: pointer;
    }

    .quiz-option label {
        cursor: pointer;
    }

    .quiz-option.correct {
        background-color: #d4edda;
        border: 2px solid #28a745;
    }

    .quiz-option.incorrect {
        background-color: #f8d7da;
        border: 2px solid #dc3545;
    }

    .submit-quiz-btn {
        display: inline-block;
        padding: 12px 30px;
        background-color: #28a745;
        color: white;
        border: none;
        border-radius: 6px;
        font-size: 1.1rem;
        cursor: pointer;
        margin: 30px 0;
        transition: background-color 0.2s;
    }

    .submit-quiz-btn:hover {
        background-color: #218838;
    }

    .submit-quiz-btn:disabled {
        background-color: #6c757d;
        cursor: not-allowed;
    }

    .quiz-results {
        padding: 20px;
        margin: 20px 0;
        border-radius: 8px;
        font-size: 1.2rem;
        font-weight: 600;
        display: none;
    }

    .quiz-results.show {
        display: block;
    }

    .quiz-results.pass {
        background-color: #d4edda;
        color: #155724;
        border: 2px solid #28a745;
    }

    .quiz-results.fail {
        background-color: #f8d7da;
        color: #721c24;
        border: 2px solid #dc3545;
    }

    .question-block {
        margin: 30px 0;
        padding: 20px;
        background-color: #f8f9fa;
        border-radius: 8px;
    }

    /* Responsive adjustments */
    @media (max-width: 600px) {
        .container {
            margin: 0;
            padding: 20px;
            border-radius: 0;
            box-shadow: none;
        }
        h1 { font-size: 2rem; }
    }
</style>
"""

TEMPLATE = """
<!DOCTYPE html>
<html lang="no">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    {css}
    {quiz_script}
</head>
<body>
    <div class="container">
        {nav_top}
        {content}
        {nav_bottom}
    </div>
</body>
</html>
"""

def parse_quiz_answers(text):
    """Extract correct answers from quiz markdown."""
    answers = {}
    
    # Find the Fasit section
    fasit_match = re.search(r'## Fasit\s*\n([\s\S]+)', text)
    if not fasit_match:
        return answers
    
    fasit_section = fasit_match.group(1)
    
    # Parse numbered answers
    answer_pattern = r'(\d+)\.\s*\*\*(.+?)\*\*'
    for match in re.finditer(answer_pattern, fasit_section):
        q_num = int(match.group(1))
        correct_answer = match.group(2).strip()
        answers[q_num] = correct_answer
    
    return answers

def generate_quiz_html(text, correct_answers):
    """Generate interactive quiz HTML from markdown."""
    lines = text.split('\n')
    html_parts = []
    current_question = None
    question_num = 0
    option_num = 0
    in_fasit = False
    
    for line in lines:
        # Skip fasit section
        if '## Fasit' in line:
            in_fasit = True
            continue
        if in_fasit:
            continue
            
        # Check for question (bold text followed by **)
        if line.strip().startswith('**') and line.strip().endswith('**') and '?' in line:
            if current_question is not None:
                html_parts.append('</div>')  # Close previous question block
            
            question_num += 1
            option_num = 0
            question_text = line.strip('*').strip()
            html_parts.append(f'<div class="question-block" id="question-{question_num}">')
            html_parts.append(f'<p><strong>{question_text}</strong></p>')
            current_question = question_num
        
        # Check for option (- [ ] format)
        elif line.strip().startswith('- [ ]'):
            option_num += 1
            option_text = line.strip()[5:].strip()
            radio_id = f'q{question_num}_opt{option_num}'
            html_parts.append(f'<div class="quiz-option" id="option-{radio_id}">')
            html_parts.append(f'<input type="radio" id="{radio_id}" name="q{question_num}" value="{option_text}">')
            html_parts.append(f'<label for="{radio_id}">{option_text}</label>')
            html_parts.append('</div>')
        
        # Regular markdown content
        elif line.strip() and not line.strip().startswith('#'):
            if not current_question:
                html_parts.append(markdown.markdown(line))
        elif line.strip().startswith('#'):
            if current_question is not None:
                html_parts.append('</div>')  # Close question block
                current_question = None
            html_parts.append(markdown.markdown(line))
    
    if current_question is not None:
        html_parts.append('</div>')  # Close last question block
    
    # Add progress counter and submit button
    html_parts.append('<div id="quiz-progress" style="margin: 20px 0; font-size: 1.1rem; font-weight: 600; color: #555;"></div>')
    html_parts.append('<button class="submit-quiz-btn" onclick="checkQuiz()">Sjekk svar</button>')
    html_parts.append('<div class="quiz-results" id="quiz-results"></div>')
    
    return '\n'.join(html_parts)

def generate_quiz_script(correct_answers):
    """Generate JavaScript for quiz checking."""
    answers_json = json.dumps(correct_answers)
    
    script = f"""
<script>
const correctAnswers = {answers_json};

// Update progress counter
function updateProgress() {{
    const totalQuestions = Object.keys(correctAnswers).length;
    let answeredCount = 0;
    
    for (let qNum in correctAnswers) {{
        const selectedOption = document.querySelector(`input[name="q${{qNum}}"]:checked`);
        if (selectedOption) {{
            answeredCount++;
        }}
    }}
    
    const progressDiv = document.getElementById('quiz-progress');
    if (progressDiv) {{
        progressDiv.textContent = `Besvart: ${{answeredCount}} av ${{totalQuestions}} spørsmål`;
        
        // Change color based on completion
        if (answeredCount === totalQuestions) {{
            progressDiv.style.color = '#28a745'; // Green when all answered
        }} else {{
            progressDiv.style.color = '#555'; // Gray otherwise
        }}
    }}
}}

// Add event listeners to all radio buttons
document.addEventListener('DOMContentLoaded', function() {{
    const allRadios = document.querySelectorAll('input[type="radio"]');
    allRadios.forEach(radio => {{
        radio.addEventListener('change', updateProgress);
    }});
    
    // Initial update
    updateProgress();
}});

function checkQuiz() {{
    const totalQuestions = Object.keys(correctAnswers).length;
    let answeredCount = 0;
    
    // Count answered questions
    for (let qNum in correctAnswers) {{
        const selectedOption = document.querySelector(`input[name="q${{qNum}}"]:checked`);
        if (selectedOption) {{
            answeredCount++;
        }}
    }}
    
    // Confirm if not all questions are answered
    if (answeredCount < totalQuestions) {{
        const unanswered = totalQuestions - answeredCount;
        const confirmMsg = `Du har ikke svart på alle spørsmålene. ${{unanswered}} spørsmål er ubesvart. Vil du fortsatt sjekke svarene?`;
        if (!confirm(confirmMsg)) {{
            return; // Cancel submission
        }}
    }}
    
    let correct = 0;
    let incorrect = 0;
    
    // Check each question
    for (let qNum in correctAnswers) {{
        const correctAnswer = correctAnswers[qNum];
        const checkboxes = document.querySelectorAll(`input[name="q${{qNum}}"]:checked`);
        
        let selectedAnswers = [];
        checkboxes.forEach(cb => selectedAnswers.push(cb.value));
        
        const isCorrect = selectedAnswers.length === 1 && selectedAnswers[0] === correctAnswer;
        
        // Mark all options for this question
        const allOptions = document.querySelectorAll(`input[name="q${{qNum}}"]`);
        allOptions.forEach(opt => {{
            const optionDiv = opt.parentElement;
            optionDiv.classList.remove('correct', 'incorrect');
            
            // Check if this is the correct answer first
            if (opt.value === correctAnswer) {{
                optionDiv.classList.add('correct');
            }} 
            // Only mark as incorrect if it's NOT the correct answer AND it's selected
            else if (opt.checked) {{
                optionDiv.classList.add('incorrect');
            }}
        }});
        
        if (isCorrect) {{
            correct++;
        }} else {{
            incorrect++;
        }}
    }}
    
    // Display results
    const resultsDiv = document.getElementById('quiz-results');
    const percentage = Math.round((correct / totalQuestions) * 100);
    const passed = percentage >= 50;
    
    resultsDiv.className = 'quiz-results show ' + (passed ? 'pass' : 'fail');
    resultsDiv.innerHTML = `
        <p>Resultat: ${{correct}} av ${{totalQuestions}} riktige (${{percentage}}%)</p>
        <p>${{passed ? '✓ Bestått!' : '✗ Ikke bestått. Prøv igjen!'}}</p>
    `;
    
    // Scroll to results
    resultsDiv.scrollIntoView({{ behavior: 'smooth', block: 'nearest' }});
    
    // Disable checkboxes after submission
    const allRadios = document.querySelectorAll('input[type="radio"]');
    allRadios.forEach(rb => rb.disabled = true);
    
    // Disable submit button
    const submitBtn = document.querySelector('.submit-quiz-btn');
    if (submitBtn) submitBtn.disabled = true;
}}
</script>
"""
    return script

def convert_files():
    base_dir = "Nettsider"
    quiz_dir = os.path.join(base_dir, "Quiz")
    os.makedirs(quiz_dir, exist_ok=True)

    files = glob.glob("*.md")
    if not files:
        print("No markdown files found.")
        return

    print(f"Found {len(files)} markdown files.")
    
    generated_pages = []

    for md_file in files:
        try:
            with open(md_file, 'r', encoding='utf-8') as f:
                text = f.read()
            
            # Check if this is a quiz file
            is_quiz = "Quizz" in md_file
            
            if is_quiz:
                # Parse quiz answers and generate interactive HTML
                correct_answers = parse_quiz_answers(text)
                html_content = generate_quiz_html(text, correct_answers)
                quiz_script = generate_quiz_script(correct_answers)
            else:
                # Convert markdown to html normally
                html_content = markdown.markdown(text, extensions=['fenced_code', 'tables', 'nl2br'])
                quiz_script = ""
            
            # Determine title from filename
            title = os.path.splitext(md_file)[0].replace("-", " ").title()
            
            # Determine output path and navigation
            if "Quizz" in md_file:
                output_subdir = "Quiz"
                output_file = os.path.join(quiz_dir, os.path.splitext(md_file)[0] + ".html")
                # Relative path back to index from Quiz subdirectory
                index_link = "../index.html"
            else:
                output_subdir = ""
                output_file = os.path.join(base_dir, os.path.splitext(md_file)[0] + ".html")
                # Relative path back to index from same directory
                index_link = "index.html"
            
            # Create navigation HTML
            nav_html = f'<div class="nav-link"><a href="{index_link}" class="nav-link">← Tilbake til oversikt</a></div>'
            
            # Create full HTML
            full_html = TEMPLATE.format(
                title=title, 
                css=CSS, 
                quiz_script=quiz_script,
                content=html_content,
                nav_top=f'<div class="nav-top">{nav_html}</div>',
                nav_bottom=f'<div class="nav-bottom">{nav_html}</div>'
            )
            
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(full_html)
                
            print(f"Converted: {md_file} -> {output_file}")
            
            # Store relative path for index
            if output_subdir:
                rel_path = f"{output_subdir}/{os.path.basename(output_file)}"
            else:
                rel_path = os.path.basename(output_file)
                
            generated_pages.append({'title': title, 'file': rel_path})
            
        except Exception as e:
            print(f"Failed to convert {md_file}: {e}")

    # Generate Index Page in Nettsider/
    if generated_pages:
        index_content = "<h1>Innholdsfortegnelse</h1><ul>"
        # Sort pages: non-quiz first, then quiz
        generated_pages.sort(key=lambda x: (1 if 'Quiz' in x['file'] else 0, x['title']))
        
        for page in generated_pages:
            index_content += f'<li><a href="{page["file"]}">{page["title"]}</a></li>'
        index_content += "</ul>"
        
        # Index page doesn't need navigation links or quiz script
        full_index_html = TEMPLATE.format(
            title="Oversikt", 
            css=CSS,
            quiz_script="",
            content=index_content,
            nav_top="",
            nav_bottom=""
        )
        
        index_file = os.path.join(base_dir, "index.html")
        with open(index_file, 'w', encoding='utf-8') as f:
            f.write(full_index_html)
        print(f"Created {index_file}")

if __name__ == "__main__":
    convert_files()

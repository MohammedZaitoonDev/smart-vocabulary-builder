# CS50 VOCAB
#### Video Demo: https://youtu.be/41aAHxDx08U?si=5FC6SJ91QHyZ_BVY
#### Description:
**Smart Vocabulary Builder** is a dynamic, full-stack web application designed to gamify the process of learning new languages. Unlike traditional flashcard applications that rely on random shuffling, this project introduces a "Mistake-Driven Learning" approach. It tracks user proficiency levels and specifically targets words that the user struggles with, ensuring mastery before progression.

The core philosophy of the application is to close the feedback loop between learning and testing. When a user makes a mistake, the system records it. When the user corrects that mistake in a future session, the system recognizes the improvement and updates the user's record instantly.

The project is built using **Flask** (Python) for the backend, **SQLite** for database management, and a combination of **HTML5, CSS3 (Bootstrap 5), and JavaScript** for a responsive frontend experience.

## Key Features

1.  **Adaptive Learning Engine:**
    * Users start at Level 0 and progress as they complete lessons.
    * The `/learn` route fetches vocabulary in batches (using SQL `OFFSET` based on the user's level) to prevent overwhelming the learner.

2.  **Intelligent Fault Tracking System:**
    * The application maintains a dedicated relational table (`faults`) that links Users to Words.
    * It tracks the `mistake_count` for each word. If a user fails a word multiple times, it bubbles up to the top of their review list, prioritizing their weakest points.

3.  **Dual-Mode Revision:**
    * **Standard Revision:** Allows users to review random words from their learned history.
    * **"Fix Your Faults" Mode:** A specialized algorithm that fetches the top 10 most frequent mistakes. This ensures users spend time on what actually needs improvement, rather than reviewing words they already know.

4.  **Smart Quiz Logic & Real-Time Feedback:**
    * The quiz interface is powered by client-side JavaScript to ensure zero latency between questions.
    * **Smart Deletion:** The backend employs a set-difference algorithm. If a user enters a quiz with 10 words and gets 2 wrong, the system calculates the 8 correct words and automatically removes them from the `faults` database, providing instant positive reinforcement.

## Files and Functionality

### `app.py`
This is the main controller of the Flask application. It orchestrates the flow of data between the SQLite database and the user interface. Key functions include:

* `index()`: Renders the dashboard. It implements conditional logic to check the user's level. If the level is 0, it hides the "Revise" and "Faults" sections to improve User Experience (UX) and prevent confusion for new users.
* `learn()`: Manages the learning session. It retrieves a fresh batch of words that the user has not seen yet. Upon successful completion, it increments the user's level in the `users` table.
* `revise()`: Fetches a random subset of words from the user's learned pool. It processes the POST request containing quiz results, updating the `faults` table for incorrect answers and removing entries for correct ones.
* `faults()`: This is the most complex route. It executes an optimized SQL query joining the `word` and `faults` tables, ordered by `mistake_count` DESC. It limits the result to 10 items to prevent server overload and browser lag.

### `templates/`
* `layout.html`: The base template containing the navigation bar, footer, and Bootstrap CDN links. It uses Jinja2 blocks to ensure a consistent design across all pages.
* `index.html`: The dashboard. It uses Jinja2 control structures (`{% if %}`) to dynamically render cards based on the user's progress. It also displays real-time statistics, such as the total number of accumulated faults.
* `quiz.html`: A highly reusable template used for all three modes (Learn, Revise, Faults). Instead of creating three separate HTML files, I used this single template and injected different data (JSON) into it. This reduces code redundancy (DRY Principle).

### `static/logic.js` (Embedded in `quiz.html`)
The logic within the `<script>` tags in `quiz.html` is critical for the application's stability. It handles:
* **Randomization:** It shuffles the choices so the correct answer is not always in the same position.
* **Infinite Loop Prevention:** One of the main challenges was generating wrong answers when the database has very few words (e.g., fewer than 4). I implemented a fallback logic: `if (wordslist.length < 4)`, the system allows duplicate wrong choices to ensure the `do-while` loop doesn't freeze the browser.
* **JSON Communication:** It collects the user's wrong answers into a JavaScript Object and serializes it to JSON before submitting the form to the backend.

### `project.db` (Schema)
The database is normalized into three tables to ensure data integrity:
1.  `user`: Stores `id`, `user_name`, `hash` (password), and `level`.
2.  `word`: A static dictionary table containing `id`, `word`, and `definition`.
3.  `faults`: A junction table with a Many-to-Many relationship between Users and Words, adding a `mistake_count` attribute.

## Design Choices

### Client-Side vs. Server-Side Processing
I debated whether to validate every answer on the server (sending a request for every question) or on the client. I chose **Client-Side Processing** for the quiz interface.
* **Reason:** Sending a request for every single question creates latency and a poor user experience. By passing the list of words as a JSON object to the frontend, the quiz feels instant and responsive. The results are sent to the server in a single batch at the end, reducing server load.

### The "Smart Deletion" Algorithm
In the `revise` and `faults` routes, I needed a way to determine which words the user answered correctly to remove them from the "Faults" list.
* **Initial Thought:** Iterate through every word and check if it was in the "wrong answers" list.
* **Optimization:** I used Python's **Set Data Structure**. By converting the list of all quiz words into a set and the list of wrong answers into another set, I could simply perform a set difference operation (`correct_words = all_words - wrong_words`). This is not only cleaner code but also computationally more efficient (O(1) lookup on average) compared to list iterations.

### Handling "Edge Cases" in Quiz Generation
A major bug encountered during development was the browser freezing when the user had faults less than 4 words. The JavaScript loop was infinitely searching for a unique 4th word for the multiple-choice options.
* **Solution:** I implemented a conditional check in the JavaScript logic. If the total pool of words is small, the constraint for "unique wrong answers" is relaxed. This ensures the application remains robust and crash-free even for users who are just starting (Level 1).

### Database Performance & Scalability
In the `/faults` route, a user could theoretically have thousands of mistakes. Loading all of them into the DOM at once would crash the browser.
* **Design Choice:** I implemented a hard `LIMIT 10` in the SQL query. This creates a "Queue" system. The user sees their top 10 mistakes; once they fix them, the next batch of 10 automatically appears. This ensures the app is scalable and performant regardless of dataset size.

## Conclusion
This project demonstrates a complete lifecycle of web development: from database design and backend logic to frontend interactivity and algorithmic problem-solving. It effectively solves the problem of vocabulary retention through automated tracking and targeted repetition.

# seed_quizzes_db.py
import sqlite3
import json

DB_FILE = 'users.db'

quizzes_data = {
    "python": [
        ("What is the output of: print(2 + 3)?", ["5", "23", "Error", "None"], "5"),
        ("Which keyword is used to define a function in Python?", ["func", "function", "def", "lambda"], "def"),
        ("What is the data type of the expression 3 / 1 in Python 3?", ["int", "float", "str", "bool"], "float"),
        ("Which data structure is ordered and immutable?", ["list", "set", "tuple", "dict"], "tuple"),
        ("How do you start a comment in Python?", ["// comment", "/* comment */", "# comment", "<!-- comment -->"], "# comment"),
    ],
    "c": [
        ("Which header file is required for printf() in C?", ["stdio.h", "conio.h", "stdlib.h", "string.h"], "stdio.h"),
        ("Which function is the entry point of a standard C program?", ["main", "start", "init", "run"], "main"),
        ("What symbol is used to indicate a single-line comment in C?", ["#", "//", "/* */", "<!-- -->"], "//"),
        ("Which data type is typically used to store a single character in C?", ["int", "char", "float", "double"], "char"),
        ("Which operator is used to get the address of a variable in C?", ["&", "*", "%", "$"], "&"),
    ],
    "cpp": [
        ("Which keyword is used to create an object-oriented class in C++?", ["struct", "class", "object", "module"], "class"),
        ("Which operator is used for scope resolution in C++?", ["::", ":", ".", "->"], "::"),
        ("What header is required to use std::cout?", ["<iostream>", "<stdio.h>", "<stream>", "<cout>"], "<iostream>"),
        ("Which feature allows functions to have the same name but different parameters?", ["Overloading", "Overriding", "Polymorphism", "Inheritance"], "Overloading"),
        ("Which keyword specifies inheritance access specifier for public inheritance?", ["private", "protected", "public", "friend"], "public"),
    ],
    "java": [
        ("Which method is the entry point for a Java application?", ["start()", "main()", "run()", "init()"], "main()"),
        ("Which keyword is used to inherit a class in Java?", ["implements", "extends", "inherits", "uses"], "extends"),
        ("Which package contains the ArrayList class?", ["java.util", "java.lang", "java.io", "java.collection"], "java.util"),
        ("What is the size (in bytes) of an int in Java?", ["2", "4", "8", "Depends on JVM"], "4"),
        ("Which keyword declares a constant value in Java?", ["const", "final", "static", "immutable"], "final"),
    ]
}

def run_seed():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    for lang, qlist in quizzes_data.items():
        cur.execute("SELECT id FROM quizzes WHERE language=?", (lang,))
        row = cur.fetchone()
        if row:
            quiz_id = row[0]
        else:
            cur.execute("INSERT INTO quizzes (language, title) VALUES (?, ?)", (lang, f"{lang.capitalize()} Basics Quiz"))
            quiz_id = cur.lastrowid

        # get existing questions
        cur.execute("SELECT question FROM questions WHERE quiz_id=?", (quiz_id,))
        existing_questions = set(r[0] for r in cur.fetchall())

        for question_text, choices_list, answer in qlist:
            if question_text not in existing_questions:
                cur.execute(
                    "INSERT INTO questions (quiz_id, question, choices, answer) VALUES (?, ?, ?, ?)",
                    (quiz_id, question_text, json.dumps(choices_list, ensure_ascii=False), answer)
                )
                existing_questions.add(question_text)

    conn.commit()
    conn.close()
    print("Seeding completed.")

if __name__ == "__main__":
    run_seed()

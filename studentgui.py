from datetime import date
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from pathlib import Path

DB_FILE = Path(__file__).with_name("students.db")


class StudentApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Student Management System")
        self.root.geometry("1050x650")
        self.root.minsize(1000, 500)

        self.conn = sqlite3.connect(DB_FILE)

        # Enable foreign key relationships
        self.conn.execute("PRAGMA foreign_keys = ON")
        
        self.create_database()
        self.create_attendance_table()
        
        self.fields = {}
        self.search_var = tk.StringVar()

        self.create_widgets()
        self.view_students()

        self.root.protocol("WM_DELETE_WINDOW", self.close_app)

    # Create database
    def create_database(self):
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS students (
                roll_no INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                age INTEGER NOT NULL,
                department TEXT NOT NULL,
                email TEXT NOT NULL,
                marks REAL NOT NULL
            )
        """)
        self.conn.commit()

     # Calculate grade based on marks
    def calculate_grade(self, marks):
        if marks >= 90:
            return "A"
        elif marks >= 80:
            return "B"
        elif marks >= 70:
            return "C"
        elif marks >= 60:
            return "D"
        else:
            return "F"

    # Show selected student's grade
    def show_grade(self):
        selected = self.tree.selection()

        if not selected:
            messagebox.showwarning(
                "Warning",
                "Please select a student first!"
            )
            return

        values = self.tree.item(selected[0], "values")

        name = values[1]
        marks = float(values[5])
        grade = self.calculate_grade(marks)

        results = {
            "A": "Excellent",
            "B": "Very Good",
            "C": "Good",
            "D": "Average",
            "F": "Fail"
        }

        messagebox.showinfo(
            "Student Grade Result",
            f"Student: {name}\n"
            f"Marks: {marks}\n"
            f"Grade: {grade}\n"
            f"Result: {results[grade]}"
        )    
        
    # Create attendance table
    def create_attendance_table(self):
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                roll_no INTEGER NOT NULL,
                attendance_date TEXT NOT NULL,
                status TEXT NOT NULL
                    CHECK(status IN ('Present', 'Absent')),
                UNIQUE(roll_no, attendance_date),
                FOREIGN KEY (roll_no)
                    REFERENCES students(roll_no)
                    ON UPDATE CASCADE
                    ON DELETE CASCADE
            )
        """)

        self.conn.commit()

    # Open attendance management window
    def open_attendance(self):
        window = tk.Toplevel(self.root)
        window.title("Student Attendance Management")
        window.geometry("650x520")

        ttk.Label(
            window,
            text="STUDENT ATTENDANCE",
            font=("Arial", 18, "bold")
        ).pack(pady=15)

        form = ttk.LabelFrame(
            window,
            text="Mark Attendance",
            padding=15
        )
        form.pack(fill="x", padx=20, pady=10)

        ttk.Label(
            form,
            text="Roll Number:"
        ).grid(row=0, column=0, padx=10, pady=10)

        roll_entry = ttk.Entry(form, width=20)
        roll_entry.grid(row=0, column=1, padx=10)

        ttk.Label(
            form,
            text="Date (YYYY-MM-DD):"
        ).grid(row=1, column=0, padx=10, pady=10)

        date_entry = ttk.Entry(form, width=20)
        date_entry.grid(row=1, column=1, padx=10)

        date_entry.insert(0, date.today().isoformat())

        ttk.Label(
            form,
            text="Attendance:"
        ).grid(row=2, column=0, padx=10, pady=10)

        status_var = tk.StringVar(value="Present")

        status_box = ttk.Combobox(
            form,
            textvariable=status_var,
            values=["Present", "Absent"],
            state="readonly",
            width=17
        )
        status_box.grid(row=2, column=1, padx=10)

        # Attendance history table
        columns = ("Date", "Status")

        history_tree = ttk.Treeview(
            window,
            columns=columns,
            show="headings",
            height=8
        )

        for column in columns:
            history_tree.heading(column, text=column)
            history_tree.column(
                column, anchor="center", width=200
            )

        history_tree.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=10
        )

        result_label = ttk.Label(
            window,
            text="Select a student to view attendance",
            font=("Arial", 11, "bold")
        )
        result_label.pack(pady=8)

        # Validate the roll number
        def get_roll():
            try:
                roll = int(roll_entry.get().strip())

                if roll <= 0:
                    raise ValueError

            except ValueError:
                messagebox.showerror(
                    "Invalid Input",
                    "Enter a valid positive roll number!",
                    parent=window
                )
                return None

            student = self.conn.execute(
                "SELECT name FROM students WHERE roll_no = ?",
                (roll,)
            ).fetchone()

            if student is None:
                messagebox.showerror(
                    "Not Found",
                    "Student does not exist!",
                    parent=window
                )
                return None

            return roll

        # Display attendance history and percentage
        def show_history():
            roll = get_roll()

            if roll is None:
                return

            rows = self.conn.execute("""
                SELECT attendance_date, status
                FROM attendance
                WHERE roll_no = ?
                ORDER BY attendance_date DESC
            """, (roll,)).fetchall()

            history_tree.delete(*history_tree.get_children())

            for attendance_date, status in rows:
                history_tree.insert(
                    "",
                    "end",
                    values=(attendance_date, status)
                )

            total = len(rows)
            present = sum(
                1 for row in rows if row[1] == "Present"
            )

            percentage = (
                present / total * 100 if total else 0
            )

            result_label.config(
                text=(
                    f"Total: {total} | Present: {present} | "
                    f"Absent: {total - present} | "
                    f"Attendance: {percentage:.2f}%"
                )
            )

        # Save attendance
        def save_attendance():
            roll = get_roll()

            if roll is None:
                return

            attendance_date = date_entry.get().strip()
            status = status_var.get()

            try:
                parsed = date.fromisoformat(attendance_date)

                if parsed.isoformat() != attendance_date:
                    raise ValueError

            except ValueError:
                messagebox.showerror(
                    "Invalid Date",
                    "Use YYYY-MM-DD format!",
                    parent=window
                )
                return

            try:
                with self.conn:
                    self.conn.execute("""
                        INSERT INTO attendance
                        (roll_no, attendance_date, status)
                        VALUES (?, ?, ?)
                        ON CONFLICT(roll_no, attendance_date)
                        DO UPDATE SET status = excluded.status
                    """, (roll, attendance_date, status))

            except sqlite3.Error as error:
                messagebox.showerror(
                    "Database Error",
                    str(error),
                    parent=window
                )
                return

            messagebox.showinfo(
                "Success",
                "Attendance saved successfully!",
                parent=window
            )

            show_history()

        button_frame = ttk.Frame(window)
        button_frame.pack(pady=10)

        ttk.Button(
            button_frame,
            text="Save Attendance",
            command=save_attendance
        ).pack(side="left", padx=10)

        ttk.Button(
            button_frame,
            text="View Attendance",
            command=show_history
        ).pack(side="left", padx=10)

    # Create interface
    def create_widgets(self):
        title = ttk.Label(
            self.root,
            text="STUDENT MANAGEMENT SYSTEM",
            font=("Arial", 22, "bold")
        )
        title.pack(pady=15)

        form = ttk.LabelFrame(
            self.root,
            text="Student Details",
            padding=15
        )
        form.pack(fill="x", padx=20, pady=10)

        labels = [
            "Roll Number",
            "Name",
            "Age",
            "Department",
            "Email",
            "Marks",
            "Grade"
        ]

        for i, label in enumerate(labels):
            row = i // 3
            col = (i % 3) * 2

            ttk.Label(
                form,
                text=label
            ).grid(
                row=row,
                column=col,
                padx=8,
                pady=10,
                sticky="w"
            )

            entry = ttk.Entry(form, width=22)
            entry.grid(
                row=row,
                column=col + 1,
                padx=8,
                pady=10
            )

            self.fields[label] = entry

        # Buttons
        button_frame = ttk.Frame(self.root)
        button_frame.pack(pady=10)

        buttons = [
            ("Add", self.add_student),
            ("Update", self.update_student),
            ("Delete", self.delete_student),
            ("View All", self.view_students),
            ("Calculate Grade", self.show_grade),
            ("Attendance", self.open_attendance),
            ("Clear", self.clear_fields)
        ]

        for text, command in buttons:
            ttk.Button(
                button_frame,
                text=text,
                command=command,
                width=15
            ).pack(side="left", padx=8)

        # Search
        search_frame = ttk.Frame(self.root)
        search_frame.pack(fill="x", padx=20, pady=10)

        ttk.Label(
            search_frame,
            text="Search Student:"
        ).pack(side="left", padx=5)

        ttk.Entry(
            search_frame,
            textvariable=self.search_var,
            width=30
        ).pack(side="left", padx=5)

        ttk.Button(
            search_frame,
            text="Search",
            command=self.search_student
        ).pack(side="left", padx=5)

        ttk.Button(
            search_frame,
            text="Show All",
            command=self.view_students
        ).pack(side="left", padx=5)

        # Student table
        table_frame = ttk.Frame(self.root)
        table_frame.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=10
        )

        columns = (
            "Roll",
            "Name",
            "Age",
            "Department",
            "Email",
            "Marks"
        )

        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            selectmode="browse"
        )

        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(
                col,
                width=140,
                anchor="center"
            )

        self.tree.column("Name", width=170)
        self.tree.column("Email", width=200)

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.tree.yview
        )

        self.tree.configure(
            yscrollcommand=scrollbar.set
        )

        self.tree.pack(
            side="left",
            fill="both",
            expand=True
        )

        scrollbar.pack(side="right", fill="y")

        self.tree.bind(
            "<<TreeviewSelect>>",
            self.select_student
        )

    # Read and validate input
    def get_data(self):
        try:
            roll = int(self.fields["Roll Number"].get())
            name = self.fields["Name"].get().strip()
            age = int(self.fields["Age"].get())
            department = self.fields["Department"].get().strip()
            email = self.fields["Email"].get().strip()
            marks = float(self.fields["Marks"].get())

            if not name or not department or not email:
                raise ValueError

            if roll <= 0 or age <= 0:
                raise ValueError

            if not 0 <= marks <= 100:
                raise ValueError

            return (
                roll,
                name,
                age,
                department,
                email,
                marks
            )

        except ValueError:
            messagebox.showerror(
                "Invalid Input",
                "Enter valid student details. "
                "Roll number and age must be positive, "
                "and marks must be between 0 and 100."
            )
            return None

    # Add student
    def add_student(self):
        data = self.get_data()

        if data is None:
            return

        try:
            with self.conn:
                self.conn.execute("""
                    INSERT INTO students
                    (roll_no, name, age, department, email, marks)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, data)

            messagebox.showinfo(
                "Success",
                "Student added successfully!"
            )

            self.clear_fields()
            self.view_students()

        except sqlite3.IntegrityError:
            messagebox.showerror(
                "Error",
                "Roll number already exists!"
            )

    # View students
    def view_students(self):
        self.tree.delete(*self.tree.get_children())

        rows = self.conn.execute(
            "SELECT * FROM students ORDER BY roll_no"
        ).fetchall()

        for row in rows:
            grade = self.calculate_grade(row[5])
            
            self.tree.insert(
                "",
                "end",
                iid=str(row[0]),
                values=(*row, grade)
            )

    # Search student
    def search_student(self):
        keyword = self.search_var.get().strip()

        if not keyword:
            self.view_students()
            return

        rows = self.conn.execute("""
            SELECT * FROM students
            WHERE CAST(roll_no AS TEXT) LIKE ?
               OR name LIKE ? COLLATE NOCASE
            ORDER BY roll_no
        """, (f"%{keyword}%", f"%{keyword}%")).fetchall()

        self.tree.delete(*self.tree.get_children())

        for row in rows:
            grade = self.calculate_grade(row[5])

            self.tree.insert(
                "",
                "end",
                iid=str(row[0]),
                values=(*row, grade)
            )

        if not rows:
            messagebox.showinfo(
                "Search",
                "No matching students found."
            )

    # Load selected student
    def select_student(self, event=None):
        selected = self.tree.selection()

        if not selected:
            return

        values = self.tree.item(
            selected[0], "values"
        )

        labels = [
            "Roll Number",
            "Name",
            "Age",
            "Department",
            "Email",
            "Marks"
        ]

        for label, value in zip(labels, values):
            self.fields[label].delete(0, tk.END)
            self.fields[label].insert(0, value)

    # Update student
    def update_student(self):
        selected = self.tree.selection()

        if not selected:
            messagebox.showwarning(
                "Warning",
                "Select a student first!"
            )
            return

        data = self.get_data()

        if data is None:
            return

        original_roll = int(selected[0])

        try:
            with self.conn:
                self.conn.execute("""
                    UPDATE students
                    SET roll_no = ?,
                        name = ?,
                        age = ?,
                        department = ?,
                        email = ?,
                        marks = ?
                    WHERE roll_no = ?
                """, (*data, original_roll))

            messagebox.showinfo(
                "Success",
                "Student updated successfully!"
            )

            self.clear_fields()
            self.view_students()

        except sqlite3.IntegrityError:
            messagebox.showerror(
                "Error",
                "That roll number already exists!"
            )

    # Delete student
    def delete_student(self):
        selected = self.tree.selection()

        if not selected:
            messagebox.showwarning(
                "Warning",
                "Select a student first!"
            )
            return

        roll = int(selected[0])

        confirm = messagebox.askyesno(
            "Confirm Delete",
            "Are you sure you want to delete this student?"
        )

        if confirm:
            with self.conn:
                self.conn.execute(
                    "DELETE FROM students WHERE roll_no = ?",
                    (roll,)
                )

            messagebox.showinfo(
                "Success",
                "Student deleted successfully!"
            )

            self.clear_fields()
            self.view_students()

    # Clear fields
    def clear_fields(self):
        for entry in self.fields.values():
            entry.delete(0, tk.END)

        self.tree.selection_remove(
            self.tree.selection()
        )

    # Close application
    def close_app(self):
        self.conn.close()
        self.root.destroy()


# Start GUI application
if __name__ == "__main__":
    root = tk.Tk()
    app = StudentApp(root)
    root.mainloop()

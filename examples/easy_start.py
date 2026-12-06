from obsidian_sdk import show, repeat, save, Database

show("Hello from ObsidianPython")
repeat(2, show, "Everything here is ordinary Python")
save("notes.txt", "My first program")

with Database("people.db") as db:
    db.create("people")
    db.add("people", name="Alex")
    show(db.all("people"))

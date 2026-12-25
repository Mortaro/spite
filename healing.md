Three rules of the self-healing compiler, in the repository `Mortaro/spite`, in this order: 1435 1433 1412

- 1435 first (D5477): a loop that adds up a list by hand becomes `var total: Integer = prices.sum()`. The owner asked for it because of the example in the README, so the example in `README.md` and `documentation/self_healing.md` changes in the same commit series, and a test holds the healed form.
- 1433 (D5464): a `while` that can only run once becomes an `if`.
- 1412: the quotes around a `Json` stay, since the text and the `Json` don't mean the same.
- For all three the program prints the same before and after. For each write the programs that look alike and must stay as they are: a rule that is too wide changes somebody's program behind their back.
- Run each rule over the compiler and the library and read every place it changes. Commit those changes apart from the rule.

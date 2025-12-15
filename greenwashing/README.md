Fortune 500 Data
1. exported from https://fortune.com/ranking/fortune500/ as fortune500_2025.tsv
2. Removed leading and trailing rows and last column in Excel
2. processed with regex 
   3. tr/"([^"\s]+?)\s"/$1/     # remove quotes with trailing spaces
   4. tr/(\d),(\d{2})/$1$2/     # remove commata
   5. tr/"(.+?)"/$1/            # remove quotes
   6. tr/\((\$\d+(\.\d{2})?)\)/-$1/ # convert negation notation
# CSV Import Quick Reference

## Essential Fields (Required)
```
f_name, lname, personal_email_id, mobile_number, batch, department, current_status
```

## Current Status Options
- `private` - Working in private organization
- `business` - Business/Entrepreneur  
- `education` - Pursuing Higher Education
- `others` - Other status

## Date Format
```
YYYY-MM-DD (e.g., 1995-03-15, 2022-06-01)
```

## Phone Format
```
10 digits only (e.g., 9876543210)
```

## Sample Data
```csv
f_name,lname,personal_email_id,mobile_number,batch,department,current_status
John,Doe,john.doe@example.com,9876543210,2020,Computer Science,private
Jane,Smith,jane.smith@example.com,9876543212,2020,Information Technology,business
```

## Files Available
- `sample_students_import.csv` - Complete template (45 fields)
- `sample_students_import_simple.csv` - Essential fields only
- `CSV_IMPORT_GUIDE.md` - Detailed documentation

## Quick Steps
1. Download sample CSV
2. Replace example data with real data
3. Upload via "Bulk Import Users"
4. Verify import results

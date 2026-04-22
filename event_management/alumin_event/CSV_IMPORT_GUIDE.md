# CSV Import Guide for Student Management

## Overview
This guide explains how to import student data using CSV files into the Alumni Event Portal system.

## Sample Files Provided

### 1. Complete Sample (`sample_students_import.csv`)
- Contains all 45 fields from the student registration form
- Includes example data for all field types
- Use this as a reference for the complete data structure

### 2. Simple Sample (`sample_students_import_simple.csv`)
- Contains only essential fields for quick import
- Perfect for basic student data entry
- Easier to understand and modify

## Field Descriptions

### Basic Information
| Field | Description | Example | Required |
|-------|-------------|---------|----------|
| `university_register_number` | University registration number | REG2024001 | Yes |
| `roll_no` | Student roll number | 2024001 | Yes |
| `f_name` | First name | John | Yes |
| `lname` | Last name | Doe | Yes |
| `student_name` | Full name | John Doe | Yes |
| `gender` | Gender (Male/Female/Other) | Male | Yes |
| `date_of_birth` | Date of birth (YYYY-MM-DD) | 1995-03-15 | Yes |
| `state` | State | Tamil Nadu | Yes |

### Contact Information
| Field | Description | Example | Required |
|-------|-------------|---------|----------|
| `mobile_number` | Primary mobile number | 9876543210 | Yes |
| `phone_number` | Secondary phone number | 9876543210 | No |
| `phone_number2` | Additional phone number | 9876543211 | No |
| `email_id` | Primary email | john.doe@example.com | Yes |
| `personal_email_id` | Personal email | john.doe@personal.com | Yes |
| `official_email_id` | Official email | john.doe@company.com | Yes |
| `linkedin_link` | LinkedIn profile URL | https://linkedin.com/in/johndoe | No |

### Academic Information
| Field | Description | Example | Required |
|-------|-------------|---------|----------|
| `batch` | Graduation batch | 2020 | Yes |
| `department` | Department/Stream | Computer Science | Yes |

### Current Status & Employment
| Field | Description | Example | Required |
|-------|-------------|---------|----------|
| `current_status` | Current status (private/business/education/others) | private | Yes |
| `current_location` | Current location | Chennai | No |
| `current_company` | Current company | Tech Solutions Pvt Ltd | No |
| `designation` | Current designation | Software Engineer | No |
| `position` | Current position | Senior Developer | No |
| `job_domain` | Job domain | Software Development | No |

### Private Organization Fields
| Field | Description | Example | Required |
|-------|-------------|---------|----------|
| `organization` | Organization name | Tech Solutions Pvt Ltd | No |
| `joining_date` | Joining date (YYYY-MM-DD) | 2022-06-01 | No |

### Business Fields
| Field | Description | Example | Required |
|-------|-------------|---------|----------|
| `business_type` | Type of business | Technology | No |
| `company_type` | Company type | Startup | No |
| `business_org_name` | Business organization name | My Startup | No |
| `business_designation` | Business designation | Founder | No |
| `business_location` | Business location | Bangalore | No |
| `website` | Business website | https://mystartup.com | No |

### Education Fields
| Field | Description | Example | Required |
|-------|-------------|---------|----------|
| `degree_program` | Degree program | PhD in Electronics | No |
| `institution` | Institution name | University of Mumbai | No |
| `education_location` | Education location | Mumbai | No |

### Family Information
| Field | Description | Example | Required |
|-------|-------------|---------|----------|
| `father_name` | Father's name | Engineer | No |
| `father_mobile_number` | Father's mobile | 9876543200 | No |
| `father_occupation` | Father's occupation | Engineer | No |
| `father_organization` | Father's organization | ABC Corp | No |
| `mother_name` | Mother's name | Teacher | No |
| `mother_mobile_number` | Mother's mobile | 9876543201 | No |
| `mother_occupation` | Mother's occupation | Teacher | No |
| `mother_organization` | Mother's organization | School | No |

### Other Information
| Field | Description | Example | Required |
|-------|-------------|---------|----------|
| `other_status_details` | Additional details | Working in software development | No |

## Current Status Options

### `private`
- Working in private organization
- Fill: `organization`, `joining_date`, `designation`

### `business`
- Business/Entrepreneur
- Fill: `business_type`, `company_type`, `business_org_name`, `business_designation`, `business_location`, `website`

### `education`
- Pursuing Higher Education
- Fill: `degree_program`, `institution`, `education_location`

### `others`
- Other status
- Fill: `other_status_details`

## Import Instructions

### Step 1: Prepare Your CSV File
1. Download the sample CSV file
2. Replace the example data with your actual student data
3. Ensure all required fields are filled
4. Save the file as CSV format

### Step 2: Upload the File
1. Go to the User Management Dashboard
2. Click on "Bulk Import Users"
3. Select your CSV file
4. Click "Import Users"

### Step 3: Verify Import
1. Check the import results
2. Review any error messages
3. Verify the imported data in the table

## Important Notes

### Date Format
- Use YYYY-MM-DD format for all dates
- Example: 1995-03-15, 2022-06-01

### Phone Numbers
- Use 10-digit format without spaces or special characters
- Example: 9876543210

### Email Validation
- Ensure valid email format
- All email fields are validated

### Required Fields
- These fields must have values: `university_register_number`, `roll_no`, `f_name`, `lname`, `student_name`, `gender`, `date_of_birth`, `state`, `mobile_number`, `email_id`, `personal_email_id`, `batch`, `department`, `current_status`

### Optional Fields
- All other fields are optional and can be left empty
- Use empty cells or leave them blank for optional fields

## Common Issues and Solutions

### Issue: Import Fails
**Solution**: Check that all required fields are filled and data formats are correct

### Issue: Date Format Error
**Solution**: Ensure dates are in YYYY-MM-DD format

### Issue: Email Validation Error
**Solution**: Check that email addresses are in valid format

### Issue: Phone Number Error
**Solution**: Ensure phone numbers are 10 digits without spaces

## Tips for Successful Import

1. **Start Small**: Test with a few records first
2. **Check Data**: Verify all data before importing
3. **Use Samples**: Follow the sample file format exactly
4. **Backup**: Keep a backup of your original data
5. **Validate**: Check imported data after import

## Support

If you encounter any issues during import:
1. Check the error messages carefully
2. Verify your data format matches the samples
3. Contact the system administrator for assistance

## File Locations

- Complete Sample: `sample_students_import.csv`
- Simple Sample: `sample_students_import_simple.csv`
- This Guide: `CSV_IMPORT_GUIDE.md`

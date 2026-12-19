variable "aws_account_id" {
  description = "Explicitly approved personal AWS account ID; provider rejects any other account."
  type        = string

  validation {
    condition     = can(regex("^[0-9]{12}$", var.aws_account_id))
    error_message = "Use the 12-digit AWS account ID."
  }
}

variable "bucket_name" {
  description = "Owner-selected globally unique private general-purpose S3 bucket name."
  type        = string
}

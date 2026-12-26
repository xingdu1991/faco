output "archive_bucket" {
  value = aws_s3_bucket.archive.bucket
}

output "archive_writer_role_arn" {
  value = aws_iam_role.writer.arn
}

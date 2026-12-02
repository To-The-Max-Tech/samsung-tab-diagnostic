# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 0.1.x   | :white_check_mark: |

## Reporting a Vulnerability

We take security seriously. This project is designed for read-only diagnostics and does not bypass device security mechanisms.

### If you discover a security vulnerability:

1. **Do NOT open a public issue** - this could expose the vulnerability
2. Email security concerns to the project maintainers
3. Include details about the vulnerability, including:
   - How to reproduce
   - Affected components
   - Potential impact
   - Suggested mitigation

### What this project is designed to do:

- ✅ Read-only USB and ADB diagnostics
- ✅ Collect device information for troubleshooting
- ✅ Generate diagnostic reports
- ✅ Provide AI-assisted recommendations

### What this project NEVER does:

- ❌ Bypass Factory Reset Protection (FRP)
- ❌ Circumvent Google account verification
- ❌ Brute-force passwords or PINs
- ❌ Access accounts without authorization
- ❌ Modify protected partitions
- ❌ Flash unauthorized firmware
- ❌ Erase or alter user data
- ❌ Disable Android security mechanisms

## Security Best Practices

### For Users:
- Review diagnostic reports before sharing
- Redact serial numbers and personal identifiers when possible
- Never share API keys or credentials from reports
- Use the tool with trusted ADB connections only

### For Developers:
- Validate all command inputs
- Use parameterized subprocess calls
- Never execute privileged ADB commands
- Follow secure coding practices
- Keep dependencies updated

## Ubuntu Version Support

This project is tested and supported on:

- Ubuntu 22.04 LTS (Jammy Jellyfish)
- Ubuntu 24.04 LTS (Noble Numbat)

Support for other Ubuntu versions may work but is not guaranteed.

## Contact

For security issues and general questions, please use the project's GitHub issue tracker with the "security" label, or contact the maintainers directly.
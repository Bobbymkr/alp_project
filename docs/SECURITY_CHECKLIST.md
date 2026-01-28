# ALP Security Checklist

## Pre-Deployment Security Verification

This checklist must be completed before deploying ALP to production environments.

---

## 🔐 Authentication & Authorization

### API Key Configuration
- [ ] **Replace default API key** in all configuration files
  - Default key: `sk-alp-prod-secure-default` must be changed
  - Locations to update:
    - `config.yaml` (uses environment variable)
    - `frontend/config.js`
    - `.env` file (create from `.env.example`)

- [ ] **Generate secure API key**
  ```bash
  # Generate a secure API key
  python -c "import secrets; print('sk-alp-' + secrets.token_urlsafe(32))"
  ```

- [ ] **Set environment variable**
  ```bash
  # Linux/Mac
  export ALP_API_KEY="your-secure-key-here"
  
  # Windows PowerShell
  $env:ALP_API_KEY="your-secure-key-here"
  ```

### Secret Key Configuration
- [ ] **Generate secure SECRET_KEY**
  ```bash
  python -c "import secrets; print(secrets.token_urlsafe(32))"
  ```

- [ ] **Update .env file** with generated key
  - Minimum 32 characters required
  - Used for encryption and session management

---

## 🔒 File & Directory Permissions

### Data Directory Security
- [ ] Restrict access to `data/` directory
  ```bash
  chmod 700 data/
  ```

- [ ] Secure ChromaDB directory
  ```bash
  chmod 700 data/chroma_db/
  ```

- [ ] Protect backup directory
  ```bash
  chmod 700 data/backups/
  ```

### Configuration File Security
- [ ] Restrict access to `.env` file
  ```bash
  chmod 600 .env
  ```

- [ ] Protect `config.yaml`
  ```bash
  chmod 644 config.yaml
  ```

---

## 🌐 Network Security

### Port Configuration
- [ ] **Verify port settings** (standardized to 8000)
  - API server: `config.yaml` port 8000
  - Docker: `docker-compose.yml` port 8000
  - Frontend: `frontend/config.js` port 8000

### CORS Configuration
- [ ] **Update allowed origins** in `config.yaml`
  - Remove `localhost` for production
  - Add production domain(s)
  ```yaml
  api:
    allowed_origins:
      - https://your-production-domain.com
      - https://www.your-production-domain.com
  ```

### Firewall Rules
- [ ] Configure firewall to allow only necessary ports
- [ ] Block direct access to ChromaDB port (if applicable)
- [ ] Enable HTTPS/TLS for production traffic

---

## 🐳 Docker Security

### Container Configuration
- [ ] **Review Dockerfile** for security best practices
  - ✅ Non-root user (`app`) configured
  - ✅ Minimal base image (python:3.11-slim)
  - [ ] Update base image to latest security patch

### Docker Compose Security
- [ ] **Secure environment variables** in `docker-compose.yml`
  - Use `.env` file for secrets
  - Never commit `.env` to version control

- [ ] **Enable Docker secrets** (for production)
  ```yaml
  secrets:
    alp_api_key:
      external: true
  ```

### Volume Security
- [ ] Restrict volume permissions
- [ ] Use named volumes for production data
- [ ] Regular backup of Docker volumes

---

## 📝 Logging & Monitoring

### Audit Logging
- [ ] **Enable security audit logging**
  - Verify `logs/security_audit.log` is writable
  - Set appropriate log rotation
  - Monitor failed login attempts

### Log File Security
- [ ] Restrict access to log directory
  ```bash
  chmod 750 logs/
  ```

- [ ] Ensure sensitive data is not logged
  - Review log output for API keys
  - Check for password leakage
  - Verify PII data handling

---

## 🔄 Backup & Recovery

### Backup Encryption
- [ ] **Verify backup encryption** is enabled
  - Check `config.yaml`: `backup_encryption_enabled: true`
  - Test backup creation and restoration

### Backup Storage
- [ ] Store backups in secure location
- [ ] Implement off-site backup strategy
- [ ] Test disaster recovery procedures

---

## 🛡️ Password & Authentication

### Password Policy
- [ ] **Verify password requirements** in `config.yaml`
  - Minimum length: 8 characters ✅
  - Uppercase required: Yes ✅
  - Lowercase required: Yes ✅
  - Digit required: Yes ✅
  - Special character: Configurable

### Account Lockout
- [ ] **Configure lockout policy**
  - Max login attempts: 3 ✅
  - Lockout duration: 300 seconds (5 minutes) ✅

---

## 📦 Dependency Security

### Python Package Security
- [ ] **Update dependencies** to latest secure versions
  ```bash
  pip list --outdated
  pip install --upgrade package-name
  ```

- [ ] **Scan for vulnerabilities**
  ```bash
  pip install safety
  safety check
  ```

### Base Image Security
- [ ] Scan Docker base image for vulnerabilities
  ```bash
  docker scan python:3.11-slim
  ```

---

## 🧪 Security Testing

### Pre-Production Testing
- [ ] **API security testing**
  - Test with invalid API keys
  - Verify authentication required on all endpoints
  - Test rate limiting (if implemented)

- [ ] **Input validation testing**
  - Test with malformed requests
  - Verify SQL injection protection
  - Test XSS protection

### Penetration Testing
- [ ] Conduct security assessment
- [ ] Review and fix identified vulnerabilities
- [ ] Document security test results

---

## 📋 Documentation Security

### Sensitive Information
- [ ] **Remove sensitive data** from documentation
  - Remove example API keys
  - Remove production credentials
  - Remove internal IP addresses

### README & Guides
- [ ] Add security warnings to README
- [ ] Update installation guide with security steps
- [ ] Include this checklist in documentation

---

## ✅ Final Verification

### Configuration Review
- [ ] All default passwords changed
- [ ] All default API keys replaced
- [ ] Environment variables properly set
- [ ] CORS origins configured for production

### Deployment Checklist
- [ ] `.env` file created with secure values
- [ ] Docker secrets configured (if using Docker)
- [ ] HTTPS/TLS certificates installed
- [ ] Firewall rules configured
- [ ] Monitoring and alerting enabled

### Security Audit
- [ ] Security checklist completed 100%
- [ ] All critical vulnerabilities resolved
- [ ] Security documentation updated
- [ ] Incident response plan in place

---

## 🚨 Emergency Contacts

### Security Incidents
- **Report vulnerabilities to:** [security@your-domain.com]
- **Security team contact:** [contact information]
- **Emergency hotline:** [phone number]

---

## 📅 Ongoing Security

### Regular Maintenance
- [ ] Schedule monthly security reviews
- [ ] Implement automated vulnerability scanning
- [ ] Keep dependencies updated
- [ ] Review and rotate API keys quarterly
- [ ] Monitor security audit logs weekly

### Compliance
- [ ] GDPR compliance (if applicable)
- [ ] HIPAA compliance (if applicable)
- [ ] Industry-specific regulations

---

## 📚 Additional Resources

- [ALP Installation Guide](INSTALL_GUIDE.md)
- [ALP User Guide](USER_GUIDE.md)
- [Docker Security Best Practices](https://docs.docker.com/engine/security/)
- [OWASP Top 10](https://owasp.org/www-project-top-ten/)

---

**Last Updated:** 2026-01-28

**Version:** 4.0.0

**Status:** ✅ Ready for Production Review

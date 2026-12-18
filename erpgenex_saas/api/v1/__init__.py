from __future__ import annotations

import frappe
from frappe.rate_limiter import rate_limit

from erpgenex_saas.api import portal
from erpgenex_saas.services import MonitoringService, PackageBuilderService, SiteManagerService, SubscriptionService
from erpgenex_saas.services.domain import DomainService


@frappe.whitelist()
def get_openapi_spec():
	from erpgenex_saas.api.openapi import build_openapi_spec

	return build_openapi_spec()


@frappe.whitelist()
def platform_health():
	return MonitoringService.platform_snapshot()


@frappe.whitelist()
def package_quote(package: str, extra_users: int = 0, extra_storage_gb: float = 0):
	breakdown = PackageBuilderService.calculate_package_price(package, extra_users, extra_storage_gb)
	return breakdown.__dict__


@frappe.whitelist()
def suspend_tenant(tenant: str, reason: str = ""):
	frappe.only_for(("System Manager", "SaaS Admin"))
	return SiteManagerService.suspend_tenant(tenant, reason).as_dict()


@frappe.whitelist()
def resume_tenant(tenant: str):
	frappe.only_for(("System Manager", "SaaS Admin"))
	return SiteManagerService.resume_tenant(tenant).as_dict()


@frappe.whitelist()
def create_domain(tenant: str, domain_name: str, domain_type: str = "Custom Domain"):
	frappe.only_for(("System Manager", "SaaS Admin", "SaaS Customer"))
	return DomainService.create_domain(tenant, domain_name, domain_type).as_dict()


@frappe.whitelist(allow_guest=True)
def guest_quote(
	base_amount: float,
	apps_amount: float = 0,
	extra_users_amount: float = 0,
	extra_storage_amount: float = 0,
	extra_services_amount: float = 0,
):
	return portal.get_subscription_quote(
		base_amount=base_amount,
		apps_amount=apps_amount,
		extra_users_amount=extra_users_amount,
		extra_storage_amount=extra_storage_amount,
		extra_services_amount=extra_services_amount,
	)


@frappe.whitelist(allow_guest=True)
def guest_register(
	customer_name: str,
	company_email: str,
	password: str,
	plan: str,
	billing_cycle: str,
	extra_users: int = 0,
	extra_storage_gb: float = 0,
):
	return portal.register_customer(
		customer_name=customer_name,
		company_email=company_email,
		password=password,
		plan=plan,
		billing_cycle=billing_cycle,
		extra_users=extra_users,
		extra_storage_gb=extra_storage_gb,
	)


@frappe.whitelist(allow_guest=True)
def get_provisioning_status(request_name: str):
	if not frappe.db.exists("Provisioning Request", request_name):
		frappe.throw("Provisioning request not found")
	doc = frappe.get_doc("Provisioning Request", request_name)
	status = {
		"status": doc.status,
		"message": doc.last_message,
		"tenant": doc.tenant,
		"last_message": doc.last_message,
	}
	if frappe.session.user != "Guest":
		status["execution_log"] = doc.execution_log
	wizard_name = frappe.db.get_value(
		"Activity Selection Wizard",
		{"tenant_name": doc.tenant},
		"name",
		order_by="creation desc",
	)
	if wizard_name:
		from erpgenex_saas.api.activity_wizard import get_wizard_status

		try:
			wizard_status = get_wizard_status(wizard_name)
		except frappe.PermissionError:
			wizard_status = {"success": False}
		if wizard_status.get("success"):
			if frappe.session.user == "Guest":
				# Guests only get progress fields — never logs/tracebacks/URLs.
				safe_keys = {
					"status", "provisioning_status", "progress", "request_status",
					"completed", "failed", "error_message", "tenant_status",
				}
				status.update({k: v for k, v in wizard_status.items() if k in safe_keys})
			else:
				status.update(wizard_status)
	return status


@frappe.whitelist(allow_guest=True)
@rate_limit(limit=10, seconds=300)
def start_provisioning(request_name: str):
	from erpgenex_saas.services.provisioning import ProvisioningService

	if not frappe.db.exists("Provisioning Request", request_name):
		frappe.throw("Provisioning request not found")
	doc = frappe.get_doc("Provisioning Request", request_name)
	if doc.status in ("Queued", "Failed"):
		ProvisioningService.run(request_name)
	return get_provisioning_status(request_name)


@frappe.whitelist()
def pause_subscription(subscription: str, reason: str = ""):
	frappe.only_for(("System Manager", "SaaS Admin", "SaaS Customer"))
	return SubscriptionService.pause(subscription, reason).as_dict()


@frappe.whitelist()
def resume_subscription(subscription: str):
	frappe.only_for(("System Manager", "SaaS Admin", "SaaS Customer"))
	return SubscriptionService.resume(subscription).as_dict()


@frappe.whitelist()
def cancel_subscription(subscription: str, reason: str = ""):
	frappe.only_for(("System Manager", "SaaS Admin", "SaaS Customer"))
	return SubscriptionService.cancel(subscription, reason).as_dict()


@frappe.whitelist()
def check_tenant_health(tenant: str):
	frappe.only_for(("System Manager", "SaaS Admin"))
	from erpgenex_saas.services.deployment import DeploymentService

	return DeploymentService.check_tenant_health(tenant)


@frappe.whitelist()
def restart_tenant_service(tenant: str):
	frappe.only_for(("System Manager", "SaaS Admin"))
	from erpgenex_saas.services.deployment import DeploymentService

	return DeploymentService.restart_tenant_service(tenant)


@frappe.whitelist()
def get_tenant_service_logs(tenant: str, tail: int = 200):
	frappe.only_for(("System Manager", "SaaS Admin"))
	from erpgenex_saas.services.deployment import DeploymentService

	return {"logs": DeploymentService.get_tenant_logs(tenant, tail=int(tail or 200))}


@frappe.whitelist()
def get_deployment_settings():
	from erpgenex_saas.services.deployment_settings import get_deployment_config

	config = get_deployment_config()
	return config.__dict__

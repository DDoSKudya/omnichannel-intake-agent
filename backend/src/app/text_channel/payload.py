from dataclasses import dataclass

from app.intake.types import CollectedSlots


@dataclass(frozen=True, slots=True)
class TextIntakeFields:
    customer_name: str = ""
    company_name: str = ""
    city_or_region: str = ""
    contact: str = ""
    preferred_contact_method: str = ""
    callback_time: str = ""
    account_or_order_id: str = ""
    product_or_service: str = ""
    urgency: str = ""
    issue_started_when: str = ""
    issue_description: str = ""
    notes: str = ""
    text: str = ""

    def to_collected(self) -> CollectedSlots:
        return build_text_collected(
            customer_name=self.customer_name,
            company_name=self.company_name,
            city_or_region=self.city_or_region,
            contact=self.contact,
            preferred_contact_method=self.preferred_contact_method,
            callback_time=self.callback_time,
            account_or_order_id=self.account_or_order_id,
            product_or_service=self.product_or_service,
            urgency=self.urgency,
            issue_started_when=self.issue_started_when,
            issue_description=self.issue_description,
        )

    def to_raw_payload(self) -> str:
        return build_text_raw(
            issue_description=self.issue_description,
            notes=self.notes,
            legacy_text=self.text,
        )

    def has_structured_input(self) -> bool:
        return any(
            value.strip()
            for value in (
                self.customer_name,
                self.company_name,
                self.city_or_region,
                self.contact,
                self.preferred_contact_method,
                self.callback_time,
                self.account_or_order_id,
                self.product_or_service,
                self.urgency,
                self.issue_started_when,
                self.issue_description,
                self.notes,
            )
        )

    def has_required_structured(self) -> bool:
        return all(
            value.strip() for value in (self.customer_name, self.contact, self.issue_description)
        )


def build_text_collected(
    *,
    customer_name: str = "",
    company_name: str = "",
    city_or_region: str = "",
    contact: str = "",
    preferred_contact_method: str = "",
    callback_time: str = "",
    account_or_order_id: str = "",
    product_or_service: str = "",
    urgency: str = "",
    issue_started_when: str = "",
    issue_description: str = "",
) -> CollectedSlots:
    values = {
        "customer_name": customer_name,
        "company_name": company_name,
        "city_or_region": city_or_region,
        "contact": contact,
        "preferred_contact_method": preferred_contact_method,
        "callback_time": callback_time,
        "account_or_order_id": account_or_order_id,
        "product_or_service": product_or_service,
        "urgency": urgency,
        "issue_started_when": issue_started_when,
        "issue_description": issue_description,
    }
    return {key: value.strip() for key, value in values.items() if value.strip()}


def build_text_raw(
    *,
    issue_description: str = "",
    notes: str = "",
    legacy_text: str = "",
) -> str:
    parts = [part.strip() for part in (issue_description, notes, legacy_text) if part.strip()]
    return "\n\n".join(parts)

from datetime import date

from perbaikan_iot.core.config import settings
from perbaikan_iot.core.database import SessionLocal
from perbaikan_iot.core.security import hash_password
from perbaikan_iot.models.device import Device
from perbaikan_iot.models.factory import Factory, Line
from perbaikan_iot.models.repair import Repair
from perbaikan_iot.repositories.device_repo import DeviceRepository
from perbaikan_iot.repositories.factory_repo import FactoryRepository
from perbaikan_iot.repositories.repair_repo import RepairRepository
from perbaikan_iot.repositories.user_repo import UserRepository
from perbaikan_iot.services.settings_service import SettingsService


def run_seed() -> None:
    db = SessionLocal()
    try:
        SettingsService(db).ensure_defaults()

        users = UserRepository(db)
        admin_user = users.get_by_username(settings.DEFAULT_ADMIN_USERNAME)
        if users.count_users() == 0:
            admin_user = users.create(
                username=settings.DEFAULT_ADMIN_USERNAME,
                full_name="System Administrator",
                password_hash=hash_password(settings.DEFAULT_ADMIN_PASSWORD),
                role="admin",
                is_active=True,
            )
            db.commit()
            print(f"Seeded default admin user: {admin_user.username}")

        if settings.SEED_SAMPLE_DATA:
            factories_repo = FactoryRepository(db)
            devices_repo = DeviceRepository(db)
            repairs_repo = RepairRepository(db)

            tech = users.get_by_username("technician")
            if not tech:
                tech = users.create(
                    username="technician",
                    full_name="Field Technician",
                    password_hash=hash_password("TechPass123!"),
                    role="technician",
                    is_active=True,
                )
                db.flush()

            def get_or_create_factory(name: str, code: str) -> Factory:
                f = factories_repo.get_factory_by_code(code)
                if not f:
                    f = factories_repo.create_factory(name=name, code=code)
                return f

            def get_or_create_line(factory: Factory, name: str, code: str) -> Line:
                line = factories_repo.get_line_by_code(factory.id, code)
                if not line:
                    line = factories_repo.create_line(factory_id=factory.id, name=name, code=code)
                return line

            fa = get_or_create_factory("Factory A", "FAC-A")
            fb = get_or_create_factory("Factory B", "FAC-B")
            fa_l1 = get_or_create_line(fa, "Line 01", "L01")
            fa_l2 = get_or_create_line(fa, "Line 02", "L02")
            fb_l1 = get_or_create_line(fb, "Line 01", "L01")

            def get_or_create_device(mcid: str, mac: str, factory: Factory, line: Line) -> Device:
                d = devices_repo.get_by_mcid(mcid)
                if not d:
                    d = devices_repo.create(
                        mcid=mcid,
                        mac_address=mac,
                        factory_id=factory.id,
                        line_id=line.id,
                        status="active",
                        notes="Sample device from blueprint.",
                    )
                return d

            d1 = get_or_create_device("MCID001", "AA:BB:CC:11:22:33", fa, fa_l1)
            d2 = get_or_create_device("MCID002", "AA:BB:CC:11:22:34", fa, fa_l2)
            get_or_create_device("MCID003", "AA:BB:CC:11:22:35", fb, fb_l1)

            sample_repairs = [
                (
                    "REP001",
                    d1,
                    fa,
                    fa_l1,
                    date(2026, 12, 10),
                    "power_supply",
                    "Device will not power on",
                    "Replaced the 24V power supply module",
                    "24V PSU Module",
                    "completed",
                ),
                (
                    "REP002",
                    d1,
                    fa,
                    fa_l1,
                    date(2026, 12, 20),
                    "network_communication",
                    "MQTT disconnected",
                    "Updated Wi-Fi config and replaced antenna cable",
                    "U.FL Antenna Cable",
                    "completed",
                ),
                (
                    "REP003",
                    d2,
                    fa,
                    fa_l2,
                    date(2026, 12, 28),
                    "sensor_failure",
                    "Sensor error",
                    "Inspecting thermocouple probe",
                    None,
                    "pending",
                ),
            ]
            for (
                code,
                dev,
                fac,
                ln,
                rdate,
                cat,
                prob,
                action,
                comp,
                st,
            ) in sample_repairs:
                if not repairs_repo.get_by_code(code):
                    repairs_repo.create(
                        Repair(
                            repair_code=code,
                            device_id=dev.id,
                            technician_id=tech.id,
                            factory_id=fac.id,
                            line_id=ln.id,
                            repair_date=rdate,
                            problem_category=cat,
                            problem=prob,
                            repair_action=action,
                            component_replaced=comp,
                            status=st,
                            is_cancelled=False,
                        )
                    )
            db.commit()
            print("Seeded sample blueprint data.")
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()

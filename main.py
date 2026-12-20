from dotenv import load_dotenv

from app.service.git import check_for_updates

load_dotenv()

import math
import sys, json
from datetime import datetime
from itertools import zip_longest
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box
from rich.text import Text

from app.menus.util import clear_screen, pause
from app.client.engsel import (
    get_balance,
    get_tiering_info,
)
from app.client.famplan import validate_msisdn
from app.menus.payment import show_transaction_history
from app.service.auth import AuthInstance
from app.menus.bookmark import show_bookmark_menu
from app.menus.account import show_account_menu
from app.menus.package import fetch_my_packages, get_packages_by_family, show_package_details
from app.menus.hot import show_hot_menu, show_hot_menu2
from app.service.sentry import enter_sentry_mode
from app.menus.purchase import purchase_by_family
from app.menus.famplan import show_family_info
from app.menus.circle import show_circle_info
from app.menus.notification import show_notification_menu
from app.menus.store.segments import show_store_segments_menu
from app.menus.store.search import show_family_list_menu, show_store_packages_menu
from app.menus.store.redemables import show_redeemables_menu
from app.client.registration import dukcapil

console = Console()


def show_main_menu(profile):
    clear_screen()

    exp_ts = profile.get("balance_expired_at") or 0
    expired_at_dt = datetime.fromtimestamp(exp_ts).strftime("%Y-%m-%d") if exp_ts else "N/A"
    balance_fmt = (
        f"{profile['balance']:,}".replace(",", ".")
        if isinstance(profile.get("balance"), int)
        else str(profile.get("balance"))
    )

    # Panel Info Akun
    info = Table.grid(expand=True, padding=(0, 1))
    info.add_column(justify="left", style="white")
    info.add_column(justify="right", style="cyan")
    info.add_row(
        f"[dim]Nomor:[/] [bold white]{profile['number']}[/]",
        f"[dim]Tipe:[/] [bold yellow]{profile['subscription_type']}[/]",
    )
    info.add_row(
        f"[dim]Pulsa:[/] [bold green]Rp {balance_fmt}[/]",
        f"[dim]Aktif:[/] [cyan]{expired_at_dt}[/]",
    )
    info.add_row(
        f"[bold yellow]{profile['point_info']}[/]",
        "",
    )

    console.print(
        Panel(
            info,
            title="[bold yellow]ENGSEL CLI DASHBOARD[/]",
            border_style="bright_cyan",
            box=box.ROUNDED,
            padding=(0, 1),
        )
    )

    # Tabel Menu 2 Kolom (otomatis rata kiri-kanan saat item ditambah)
    menu = Table(
        show_header=True,
        header_style="bold bright_cyan",
        box=box.ROUNDED,
        border_style="blue",
        expand=True,
        padding=(0, 1),
    )
    menu.add_column("AKUN & PAKET", style="white", ratio=1)
    menu.add_column("STORE & LAINNYA", style="white", ratio=1)

    all_items = [
        "[bold green][ 1][/] [spring_green2]Login / Ganti Akun[/]",
        "[bold green][ 2][/] [spring_green2]Paket Saya[/]",
        "[bold red][ 3][/] [gold1]Beli HOT[/]",
        "[bold red][ 4][/] [gold1]Beli HOT-2[/]",
        "[bold green][ 5][/] [aquamarine1]Option Code[/]",
        "[bold green][ 6][/] [aquamarine1]Family Code[/]",
        "[bold yellow][ 7][/] [gold1]Family (Loop)[/]",
        "[bold cyan][ 8][/] [sky_blue1]Riwayat Transaksi[/]",
        "[bold cyan][ 9][/] [sky_blue1]Family / Akrab[/]",
        "[bold cyan][10][/] [sky_blue1]Circle[/]",
        "[bold yellow][ R][/] [plum1]Register[/]",
        "[bold yellow][ N][/] [aquamarine1]Notifikasi[/]",
        "[bold magenta][11][/] [aquamarine1]Store Segments[/]",
        "[bold magenta][12][/] [aquamarine1]Store Family List[/]",
        "[bold magenta][13][/] [aquamarine1]Store Packages[/]",
        "[bold magenta][14][/] [plum1]Redeemables[/]",
        "[bold bright_green][15][/] [gold1]XCP[/]",
        "[bold bright_green][16][/] [spring_green2]XCP Add On 10GB[/]",
        "[bold bright_green][17][/] [spring_green2]XCP Add On 15GB[/]",
        "[bold bright_green][18][/] [spring_green2]Xtra Combo Flex[/]",
        "[bold yellow][ V][/] [sky_blue1]Validate MSISDN[/]",
        "[bold orange1][00][/] [gold1]Bookmark Paket[/]",
        "[bold red][99][/] [salmon1]Tutup Aplikasi[/]",
        Text("[t] pause • [s] sentry", style="dim"),
    ]

    mid = math.ceil(len(all_items) / 2)
    left_items = all_items[:mid]
    right_items = all_items[mid:]

    for left, right in zip_longest(left_items, right_items, fillvalue=""):
        menu.add_row(left, right)

    console.print(menu)


def main():
    while True:
        active_user = AuthInstance.get_active_user()

        # Logged in
        if active_user is not None:
            balance = get_balance(AuthInstance.api_key, active_user["tokens"]["id_token"])
            balance_remaining = balance.get("remaining")
            balance_expired_at = balance.get("expired_at")

            point_info = "Points: N/A | Tier: N/A"

            if active_user["subscription_type"] == "PREPAID":
                tiering_data = get_tiering_info(AuthInstance.api_key, active_user["tokens"])
                tier = tiering_data.get("tier", 0)
                current_point = tiering_data.get("current_point", 0)
                point_info = f"Points: {current_point} | Tier: {tier}"

            profile = {
                "number": active_user["number"],
                "subscriber_id": active_user["subscriber_id"],
                "subscription_type": active_user["subscription_type"],
                "balance": balance_remaining,
                "balance_expired_at": balance_expired_at,
                "point_info": point_info,
            }

            show_main_menu(profile)

            choice = console.input("\n[bold bright_cyan]Pilih menu > [/]").strip()

            # Testing shortcuts
            if choice.lower() == "t":
                pause()
            elif choice == "1":
                selected_user_number = show_account_menu()
                if selected_user_number:
                    AuthInstance.set_active_user(selected_user_number)
                else:
                    console.print("[bold red]No user selected or failed to load user.[/]")
                continue
            elif choice == "2":
                fetch_my_packages()
                continue
            elif choice == "3":
                show_hot_menu()
            elif choice == "4":
                show_hot_menu2()
            elif choice == "5":
                option_code = input("Enter option code (or '99' to cancel): ")
                if option_code == "99":
                    continue
                show_package_details(
                    AuthInstance.api_key,
                    active_user["tokens"],
                    option_code,
                    False,
                )
            elif choice == "6":
                family_code = input("Enter family code (or '99' to cancel): ")
                if family_code == "99":
                    continue
                get_packages_by_family(family_code)
            elif choice == "7":
                family_code = input("Enter family code (or '99' to cancel): ")
                if family_code == "99":
                    continue

                start_from_option = input("Start purchasing from option number (default 1): ")
                try:
                    start_from_option = int(start_from_option)
                except ValueError:
                    start_from_option = 1

                use_decoy = input("Use decoy package? (y/n): ").lower() == "y"
                pause_on_success = input("Pause on each successful purchase? (y/n): ").lower() == "y"
                delay_seconds = input("Delay seconds between purchases (0 for no delay): ")
                try:
                    delay_seconds = int(delay_seconds)
                except ValueError:
                    delay_seconds = 0
                purchase_by_family(
                    family_code,
                    use_decoy,
                    pause_on_success,
                    delay_seconds,
                    start_from_option,
                )
            elif choice == "8":
                show_transaction_history(AuthInstance.api_key, active_user["tokens"])
            elif choice == "9":
                show_family_info(AuthInstance.api_key, active_user["tokens"])
            elif choice == "10":
                show_circle_info(AuthInstance.api_key, active_user["tokens"])
            elif choice == "11":
                input_11 = input("Is enterprise store? (y/n): ").lower()
                is_enterprise = input_11 == "y"
                show_store_segments_menu(is_enterprise)
            elif choice == "12":
                input_12_1 = input("Is enterprise? (y/n): ").lower()
                is_enterprise = input_12_1 == "y"
                show_family_list_menu(profile["subscription_type"], is_enterprise)
            elif choice == "13":
                input_13_1 = input("Is enterprise? (y/n): ").lower()
                is_enterprise = input_13_1 == "y"
                show_store_packages_menu(profile["subscription_type"], is_enterprise)
            elif choice == "14":
                input_14_1 = input("Is enterprise? (y/n): ").lower()
                is_enterprise = input_14_1 == "y"
                show_redeemables_menu(is_enterprise)
            elif choice == "15":
                get_packages_by_family("23b71540-8785-4abe-816d-e9b4efa48f95")
            elif choice == "16":
                get_packages_by_family("7658c955-a0b9-405f-bb17-de7f43d1a946")
            elif choice == "17":
                get_packages_by_family("45c3a622-8c06-4bb1-8e56-bba1f3434600")
            elif choice == "18":
                get_packages_by_family("4a1acab0-da54-462c-84b1-25fd0efa9318")
            elif choice == "00":
                show_bookmark_menu()
            elif choice == "99":
                console.print("[bold yellow]Exiting the application.[/]")
                sys.exit(0)
            elif choice.lower() == "r":
                msisdn = input("Enter msisdn (628xxxx): ")
                nik = input("Enter NIK: ")
                kk = input("Enter KK: ")

                res = dukcapil(
                    AuthInstance.api_key,
                    msisdn,
                    kk,
                    nik,
                )
                print(json.dumps(res, indent=2))
                pause()
            elif choice.lower() == "v":
                msisdn = input("Enter the msisdn to validate (628xxxx): ")
                res = validate_msisdn(
                    AuthInstance.api_key,
                    active_user["tokens"],
                    msisdn,
                )
                print(json.dumps(res, indent=2))
                pause()
            elif choice.lower() == "n":
                show_notification_menu()
            elif choice.lower() == "s":
                enter_sentry_mode()
            else:
                console.print("[bold red]Invalid choice. Please try again.[/]")
                pause()
        else:
            # Not logged in
            selected_user_number = show_account_menu()
            if selected_user_number:
                AuthInstance.set_active_user(selected_user_number)
            else:
                console.print("[bold red]No user selected or failed to load user.[/]")


if __name__ == "__main__":
    try:
        console.print("[cyan]Checking for updates...[/]")
        need_update = check_for_updates()
        if need_update:
            pause()

        main()
    except KeyboardInterrupt:
        console.print("\n[bold yellow]Exiting the application.[/]")

import sys
from pathlib import Path
import smtplib
import ssl
import yaml
import pandas as pd
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.db_manager import get_entries_by_date, get_learner_by_id, mark_email_sent

BASE_DIR = PROJECT_ROOT
CONFIG_PATH = BASE_DIR / 'config' / 'credentials.yaml'

def send_daily_reports(date, sender_email, app_password):
    entries_df = get_entries_by_date(date)
    if entries_df.empty:
        print(f"No entries for {date}")
        return [], []
    
    successful_sends = []
    errors = []
    
    smtp_server = "smtp.gmail.com" if "@gmail.com" in sender_email.lower() else "smtp.office365.com"
    smtp_port = 587
    
    server = None
    try:
        context = ssl.create_default_context()
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls(context=context)
        server.login(sender_email, app_password)
        
        for _, entry in entries_df.iterrows():
            learner = get_learner_by_id(entry['learner_id'])
            if learner is None:
                errors.append(f"Learner {entry['learner_id']} not found")
                continue
                
            subject = f"Terugvoering van Wiskunde Klasaktiwiteite vir {date}"
            learner_name = learner['learner_name']
            
            ATTENDANCE_MAP_REVERSE = {
                0: "was vandag afwesig vir klas.",
                1: "was by die skool maar besig met ander aktiwiteite.",
                2: "het klastoetsgeskryf vandag.",
                3: "die onderwyser was nie teenwoordig nie, het toesig gehad.",
                4: "het geen klas gehad vandag nie.",
                5: "was teenwoordig vandag."
            }
            attendance = ATTENDANCE_MAP_REVERSE.get(entry['present'], "was teenwoordig")
            hw_level = entry['homework_level'] or 'Geen'
            hw_desc = entry['homework_description'] or 'Geen'
            comment = entry['comments'] or ''
            
            try:
                next_int = entry['next_intervention_date']
                if pd.isna(next_int):
                    next_int = 'Geen'
            except KeyError:
                next_int = 'Geen'
            
            recipients_info = [
                {'email': learner['learner_email'], 'name': learner_name},
                {'email': learner['parent_email'], 'name': learner['parent_name']}
            ]
            
            for recipient in recipients_info:
                if not recipient['email']:
                    continue
                    
                body = f"""Geagte {recipient['name']}

Vandag se Wiskunde Verslag: Bywoning: {learner_name} {attendance}
Huiswerk voltooing: {hw_level}

Volgende Periode Huiswerk: {hw_desc}
Volgende Intervensie Datum: {next_int}

Algemene Aankondiging: {comment}

Onthou:
•	Ons leer Wiskunde deur dit te doen.
•	Ons verstaan Wiskunde deur dit te verduidelik.

Grabbie Groete
Herholdt Bezuidenhout

Gebruik https://math-gpt.org/chat as jou tutor
Gratis toegang tot ekstra video verduidelikings  en werkvelle. (Toegang is datavry!) Stellenbosch Universiteit se Telematics Program: https://schools.sun.ac.za/ """
                
                msg = MIMEMultipart()
                msg['From'] = sender_email
                msg['To'] = recipient['email']
                msg['Subject'] = subject
                msg.attach(MIMEText(body, 'plain', 'utf-8'))
                
                try:
                    server.send_message(msg)
                    mark_email_sent(entry['id'])
                    successful_sends.append(f"{recipient['name']} ({recipient['email']})")
                except Exception as e:
                    errors.append(f"Failed to send to {recipient['name']} ({recipient['email']}): {str(e)}")
                    
    except Exception as e:
        errors.append(f"SMTP Connection Error: {str(e)}")
    finally:
        if server:
            server.quit()
            
    return successful_sends, errors

def send_bulk_range_reports(reports_data, start_date, end_date, sender_email, app_password):
    successful_sends = []
    errors = []
    
    server = None
    try:
        smtp_server = "smtp.gmail.com" if "@gmail.com" in sender_email.lower() else "smtp.office365.com"
        context = ssl.create_default_context()
        server = smtplib.SMTP(smtp_server, 587)
        server.starttls(context=context)
        server.login(sender_email, app_password)
        
        ATTENDANCE_MAP_REVERSE = {
            0: "was vandag afwesig vir klas.",
            1: "was by die skool maar besig met ander aktiwiteite.",
            2: "het klastoetsgeskryf vandag.",
            3: "die onderwyser was nie teenwoordig nie, het toesig gehad.",
            4: "het geen klas gehad vandag nie.",
            5: "was teenwoordig vandag."
        }

        for learner, df_report in reports_data:
            if df_report.empty:
                continue
                
            total_periods = len(df_report)
            df_report['attendance_text'] = df_report['present'].map(ATTENDANCE_MAP_REVERSE)
            
            att_counts = df_report['attendance_text'].value_counts(normalize=True) * 100
            hw_counts = df_report['homework_level'].value_counts(normalize=True) * 100
            
            nl = '\n'
            att_str = nl.join([f"- {k}: {int(len(df_report[df_report['attendance_text']==k]))} ({v:.1f}%)" for k, v in att_counts.items()])
            hw_str = nl.join([f"- {k}: {int(len(df_report[df_report['homework_level']==k]))} ({v:.1f}%)" for k, v in hw_counts.items()])
            
            learner_name = learner['learner_name']
            
            recipients_info = [
                {'email': learner['learner_email'], 'name': learner_name},
                {'email': learner['parent_email'], 'name': learner['parent_name']}
            ]
            
            for recipient in recipients_info:
                if not recipient['email'] or pd.isna(recipient['email']) or str(recipient['email']).strip() == "":
                    continue
                    
                body = f"""Geagte {recipient['name']},

Hier is 'n opsommingsverslag van {learner_name} se Wiskunde klasaktiwiteite vir die tydperk {start_date} tot {end_date}.

Totale periodes gemonitor in hierdie tyd: {total_periods}

[BYWONING OORSIG]
{att_str}

[HUISWERK OORSIG]
{hw_str}

Onthou:
•	Ons leer Wiskunde deur dit te doen.
•	Ons verstaan Wiskunde deur dit te verduidelik.

Grabbie Groete
Herholdt Bezuidenhout

Gebruik https://math-gpt.org/chat as jou tutor
Gratis toegang tot ekstra video verduidelikings  en werkvelle. (Toegang is datavry!) Stellenbosch Universiteit se Telematics Program: https://schools.sun.ac.za/"""

                msg = MIMEMultipart()
                msg['From'] = sender_email
                msg['To'] = recipient['email']
                msg['Subject'] = f"Wiskunde Opsommingsverslag vir {learner_name}: {start_date} tot {end_date}"
                msg.attach(MIMEText(body, 'plain', 'utf-8'))
                
                try:
                    server.send_message(msg)
                    successful_sends.append(f"{recipient['name']} ({recipient['email']})")
                except Exception as e:
                    errors.append(f"Failed to send to {recipient['name']} ({recipient['email']}): {str(e)}")
                    
    except Exception as e:
        errors.append(f"SMTP Connection Error: {str(e)}")
    finally:
        if server:
            server.quit()
            
    return successful_sends, errors
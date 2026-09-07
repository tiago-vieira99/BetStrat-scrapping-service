from flask import Flask, jsonify, request
import scrapping
import bttsOneHalf
import aDaScrappings
import difflib
import json
import time
from collections import OrderedDict
import sys, os
import datetime
from selenium.webdriver.chrome.options import Options
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver import ActionChains
import time
import logging
import threading
import ast
import requests
import base64

def set_chrome_options() -> Options:
    """Sets chrome options for Selenium.
    Chrome options for headless browser is enabled.
    """
    chrome_options = Options()
    #chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--start-maximized") 
    chrome_options.add_argument("--disable-extensions") 
    chrome_options.add_argument("--disable-infobars") 
    chrome_options.add_argument("--disable-notifications") 

    chrome_prefs = {}
    chrome_options.experimental_options["prefs"] = chrome_prefs
    chrome_prefs["profile.default_content_settings"] = {"images": 2}
    return chrome_options

app = Flask(__name__)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

@app.route('/specific-matches', methods=['POST'])
def get_specific_matches_data():
    data = request.get_json()
    thread = threading.Thread(target=scrape_specific_matches, args=(data,))
    thread.start()
    return jsonify({"status": "started"}), 202

def scrape_specific_matches(data):
    allLeagues = True #used only for historic-data, so always true

    for i, (key, value) in enumerate(data.items(), 1):
        print(f"Processing {i}/{len(data)}\n")
        logging.info("Getting specific match for: " + key + " - " + str(value['url']))

        matchesList = {}

        # Use Zyte to extract the page
        api_response = requests.post(
           "https://api.zyte.com/v1/extract",
            auth=("9bc522399527429ea79b40a3fcecc7f8", ""),  # Your API key goes in place of the dots
            json={
                "url": "http://www.worldfootball.net" + str(value['url']),
                "httpResponseBody": True,
                "followRedirect": True,
            },
            timeout=300,
        )

        try:
            source_code = api_response.json().get("httpResponseBody")
            # Decode from Base64
            source_code = base64.b64decode(source_code).decode('utf-8')
            specificMatch = scrapping.getSpecificMatchFromWF("http://www.worldfootball.net" + str(value['url']), key, value['season'], source_code)
            specificMatch['url'] = value['url']
            matchesList[key] = {}
            matchesList[key]['specificMatch'] = specificMatch
            bttsOneHalf.publish_match(matchesList, "specific_matches")
        except Exception as e:
            logging.error("ERROR getting specific match: " + str(value['url']) + " for " + key)
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            logging.info(exc_type, fname, exc_tb.tb_lineno)
            continue
        #break

    return "done."

@app.route('/last-matches/<int:n>', methods=['POST'])
def get_last_n_matches(n):
    data = request.get_json()
    thread = threading.Thread(target=scrape_last_n_matches, args=(data,n))
    thread.start()
    return jsonify({"status": "started"}), 202

def scrape_last_n_matches(data, n):
    allLeagues = True #used only for historic-data, so always true

    for i, (key, value) in enumerate(data.items(), 1):
        print(f"Processing {i}/{len(data)}\n")
        lastMatchesList = {}
        # driver = webdriver.Remote("http://selenium:4444", options=webdriver.ChromeOptions(), keep_alive=True)
        # driver.maximize_window()
        # #time.sleep(1)
        
        # source_code = scrapping.getWFSourceHtmlCode(value['url'].replace('/all-matches', f"/vs{value['season']}/all-matches"), driver)
        # driver.quit() #very important

        # Use Zyte to extract the page
        time.sleep(1)  # Add a delay of 1 second before making the request
        api_response = requests.post(
           "https://api.zyte.com/v1/extract",
            auth=("9bc522399527429ea79b40a3fcecc7f8", ""),  # Your API key goes in place of the dots
            json={
                "url": value['url'].replace('/all-matches', f"/vs{value['season']}/all-matches"),
                "httpResponseBody": True,
                "followRedirect": True,
            },
            timeout=300,
        )

        try:
            source_code = api_response.json().get("httpResponseBody")
            # Decode from Base64
            source_code = base64.b64decode(source_code).decode('utf-8')

            lastMatches = scrapping.getLastNMatchesFromWF(value['url'], n, key, allLeagues, value['season'], source_code)
            lastMatchesList[key] = {}
            lastMatchesList[key]['lastMatches'] = lastMatches
            bttsOneHalf.publish_match(lastMatchesList, "historic_last_matches")
            logging.info("published " + str(len(lastMatches)) + " matches for: " + str(key))
        except Exception as e:
            logging.error("ERROR getting last matches for " + key)
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            logging.info(exc_type, fname, exc_tb.tb_lineno)
            continue
        #break

    return "done."

@app.route('/last-match', methods=['POST'])
def get_last_margin_wins_matches():
    allLeagues = True #used only for historic-data, so always true
    data = request.get_json()

    for key, value in data.items():
        lastMatchesList = {}
        # driver = webdriver.Remote("http://selenium:4444", options=webdriver.ChromeOptions(), keep_alive=True)
        # driver.maximize_window()
        # #time.sleep(1)
        # source_code = scrapping.getWFSourceHtmlCode(value['url'], driver)
        # driver.quit() #very important

        # Use Zyte to extract the page
        api_response = requests.post(
           "https://api.zyte.com/v1/extract",
            auth=("9bc522399527429ea79b40a3fcecc7f8", ""),  # Your API key goes in place of the dots
            json={
                "url": value['url'],
                "httpResponseBody": True,
                "followRedirect": True,
            },
            timeout=60,
        )

        source_code = api_response.json().get("httpResponseBody")
        # Decode from Base64
        source_code = base64.b64decode(source_code).decode('utf-8')

        try:
            lastMatches = scrapping.getLastNMatchesFromWF(value['url'], 1, key, allLeagues, value['season'], source_code)
            lastMatchesList[key] = {}
            lastMatchesList[key]['lastMatches'] = lastMatches
            bttsOneHalf.publish_match(lastMatchesList, "progressive_last_matches")
        except Exception as e:
            logging.error("ERROR getting last matches for " + key)
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            logging.info(exc_type, fname, exc_tb.tb_lineno)
            continue

    return jsonify(lastMatchesList)

@app.route('/next-matches', methods=['POST'])
def get_next_match():
    nextMatchesList = {}
    data = request.get_json()

    for key, value in data.items():
        # driver = webdriver.Remote("http://selenium:4444", options=webdriver.ChromeOptions(), keep_alive=True)
        # driver.maximize_window()
        # source_code = scrapping.getWFSourceHtmlCode(value['url'], driver)
        # driver.quit() #very important

        # Use Zyte to extract the page
        api_response = requests.post(
           "https://api.zyte.com/v1/extract",
            auth=("9bc522399527429ea79b40a3fcecc7f8", ""),  # Your API key goes in place of the dots
            json={
                "url": value['url'],
                "httpResponseBody": True,
                "followRedirect": True,
            },
            timeout=60,
        )

        source_code = api_response.json().get("httpResponseBody")
        # Decode from Base64
        source_code = base64.b64decode(source_code).decode('utf-8')

        try:
            allLeagues = False
            if value['allLeagues'] == 'true':
                allLeagues = True
            nextMatches = scrapping.getNextMatchFromWF(value['url'], key, value['season'], allLeagues, source_code)
            nextMatchesList[key] = {}
            nextMatchesList[key]['nextMatches'] = nextMatches
        except Exception as e:
            logging.error("ERROR getting next match for " + key)
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            logging.info(exc_type, fname, exc_tb.tb_lineno)
            continue

    
    return jsonify(nextMatchesList)


@app.route('/league-teams', methods=['POST'])
def get_all_league_teams():
    try:
        # driver = webdriver.Remote("http://selenium:4444", options=webdriver.ChromeOptions(), keep_alive=True)
        # driver.maximize_window()
        
        if "worldfootball" in request.data.decode("utf-8"):
            return jsonify(scrapping.getLeagueTeamsFromWF(request.data, None))
        else:
            return 'url not supported'
    except Exception as e:
        return jsonify({'error': str(e)})
    # finally:
    #     driver.quit() #very important


@app.route('/kelly-strats/next-matches-links', methods=['GET'])
def get_next_matches_links():
    today = datetime.date.today()

    # Calculate tomorrow and the day after tomorrow
    tomorrow = today + datetime.timedelta(days=1)
    day_after_tomorrow = today + datetime.timedelta(days=2)

    # Format the dates as mm/dd
    tomorrow_formatted = tomorrow.strftime("%d")
    day_after_tomorrow_formatted = day_after_tomorrow.strftime("%d")
    tomorrow_month = tomorrow.strftime("%m")
    after_tomorrow_month = day_after_tomorrow.strftime("%m")

    tomorrow_link = "https://www.academiadasapostas.com/stats/livescores/2025/" + tomorrow_month + "/" + tomorrow_formatted
    after_tomorrow_link = "https://www.academiadasapostas.com/stats/livescores/2025/" + after_tomorrow_month + "/" + day_after_tomorrow_formatted
    adaLinks = []
    #adaLinks.append(tomorrow_link)
    #adaLinks.append(after_tomorrow_link)
    adaLinks.append("https://www.academiadasapostas.com/stats/livescores/2026/03/12")
    adaLinks.append("https://www.academiadasapostas.com/stats/livescores/2026/03/13")
    adaLinks.append("https://www.academiadasapostas.com/stats/livescores/2026/03/14")
    adaLinks.append("https://www.academiadasapostas.com/stats/livescores/2026/03/15")
    matchesLinks = []

    for link in adaLinks:
        logging.info("getting matches links for: " + link)
        matchesLinks += aDaScrappings.getAdaMatchesLinks(link);#aDaScrappings.getAdaMatchesLinks("https://www.academiadasapostas.com/stats/livescores/2025/06/" + str("%02d" % d))#
            
    return matchesLinks


@app.route('/kelly-strats/matches-results-under25', methods=['POST'])
def kelly_under25_matches_results():
    data = request.get_json()
    thread = threading.Thread(target=scrapeMatchesResultsInBackground, args=(data, "under25-results"))
    thread.start()
    return jsonify({"status": "started"}), 202

@app.route('/kelly-strats/matches-results-over25', methods=['POST'])
def kelly_over25_matches_results():
    data = request.get_json()
    thread = threading.Thread(target=scrapeMatchesResultsInBackground, args=(data, "over25-results"))
    thread.start()
    return jsonify({"status": "started"}), 202


@app.route('/kelly-strats/matches-results-btts-one-half', methods=['POST'])
def kelly_btts_one_half_matches_results():
    data = request.get_json()
    thread = threading.Thread(target=scrapeMatchesResultsInBackground, args=(data, "btts-one-half-results"))
    thread.start()
    return jsonify({"status": "started"}), 202


def scrapeMatchesResultsInBackground(data, strategy):
    print(data)
    try:
        for element in data:
            try:
                match = aDaScrappings.getMatchFinalResultFromAdA(element)
                logging.info(match)
                bttsOneHalf.publish_match(match, strategy)
                time.sleep(2)
            except Exception as e:
                logging.info(e)
                exc_type, exc_obj, exc_tb = sys.exc_info()
                fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                logging.info(exc_type, fname, exc_tb.tb_lineno)
                continue
    except Exception as e:
        logging.info(e)
        exc_type, exc_obj, exc_tb = sys.exc_info()
        fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
        logging.info(exc_type, fname, exc_tb.tb_lineno)
        return ({'error': str(e)})


@app.route('/1xover/next-matches', methods=['POST'])
def test_1xO25_matches():
    data = request.get_json()
    try:
        matchesToBet = []
        for element in data:
            try:
                match = aDaScrappings.getAdaMatchesStats(element)

                if len(match) > 0:
                    if (float(match[0]["v1_odd"]) < float(match[0]["v2_odd"]) and float(match[0]["home_scored_goals_avg_at_home_pre"]) >= 2 and float(match[0]["away_conceded_goals_avg_at_away_pre"]) >= 2): 
                        matchesToBet.append(match[0])
            except Exception as e:
                logging.info(e)
                exc_type, exc_obj, exc_tb = sys.exc_info()
                fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                logging.info(exc_type, fname, exc_tb.tb_lineno)
                print(match)
                continue
            #break
        return matchesToBet
    except Exception as e:
        logging.info(e)
        exc_type, exc_obj, exc_tb = sys.exc_info()
        fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
        logging.info(exc_type, fname, exc_tb.tb_lineno)
        return ({'error': str(e)})

@app.route('/goalsfest-bm/next-matches', methods=['POST'])
def test_goalsFestBetaminic_matches():
    data = request.get_json()
    try:
        matchesToBet = []
        for element in data:
            try:
                match = aDaScrappings.getAdaMatchesStats(element)

                if len(match) > 0:

                    num_last_home_team_overs = 0
                    for last_match_home_team in ast.literal_eval(match[0]["last_home_team_matches"])[:5]:
                        if int(last_match_home_team.split('|')[3].strip().split('-')[0]) + int(last_match_home_team.split('|')[3].strip().split('-')[1]) > 2:
                            num_last_home_team_overs += 1

                    num_last_away_team_overs = 0
                    for last_match_away_team in ast.literal_eval(match[0]["last_away_team_matches"])[:5]:
                        if int(last_match_away_team.split('|')[3].strip().split('-')[0]) + int(last_match_away_team.split('|')[3].strip().split('-')[1]) > 2:
                            num_last_away_team_overs += 1

                    if (float(match[0]["away_total_goals_avg_global_pre"]) >= 1 and float(match[0]["home_total_goals_avg_global_pre"]) >= 1 and num_last_home_team_overs >= 4 and num_last_away_team_overs >= 4 and float(match[0]["league_avg_goals"]) >= 3): 
                        matchesToBet.append(match[0])
            except Exception as e:
                logging.info(e)
                exc_type, exc_obj, exc_tb = sys.exc_info()
                fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                logging.info(exc_type, fname, exc_tb.tb_lineno)
                print(match)
                continue
            #break
        return matchesToBet
    except Exception as e:
        logging.info(e)
        exc_type, exc_obj, exc_tb = sys.exc_info()
        fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
        logging.info(exc_type, fname, exc_tb.tb_lineno)
        return ({'error': str(e)})


def over25_get_next_matches():

    thread = threading.Thread(target=scrapeMatchesInBackground, args=(data,))
    thread.start()
    return jsonify({"status": "started"}), 202


@app.route('/kelly-strats/next-matches', methods=['POST'])
def scrapeMatchesInBackground():
    data = request.get_json()
    try:
        matchesToBet = {}
        over25Matches = []
        under25Matches = []
        bttsOneHalfMatches = []
        for element in data:
            try:
                match = aDaScrappings.getAdaMatchesStats(element)
                if filter_criteria_over25_match(match[0]):
                    logging.info(match[0])
                    over25Matches.append(match[0])
                    #bttsOneHalf.publish_match(match[0], "Over25")
                if filter_criteria_btts_match(match[0]):
                    logging.info(match[0])
                    bttsOneHalfMatches.append(match[0]) 
                    #bttsOneHalf.publish_match(match[0], "BTTSOneHalf")
                if filter_criteria_under25_match(match[0]):
                    logging.info(match[0])
                    under25Matches.append(match[0]) 
                    #bttsOneHalf.publish_match(match[0], "Under25")
                time.sleep(2)
            except Exception as e:
                logging.info(e)
                exc_type, exc_obj, exc_tb = sys.exc_info()
                fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                logging.info(exc_type, fname, exc_tb.tb_lineno)
                continue
        matchesToBet['over25'] = over25Matches
        matchesToBet['bttsOneHalf'] = bttsOneHalfMatches
        matchesToBet['under25'] = under25Matches
        print(len(over25Matches))
        print(len(under25Matches))
        print(len(bttsOneHalfMatches))
        return matchesToBet
    except Exception as e:
        logging.info(e)
        exc_type, exc_obj, exc_tb = sys.exc_info()
        fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
        logging.info(exc_type, fname, exc_tb.tb_lineno)
        return ({'error': str(e)})

def filter_criteria_over25_match(match):
    last_home_team_matches = match['last_home_team_matches'].replace("', '", "\", \"").replace("', ", "\", ").replace(", '", ", \"").replace("']", "\"]").replace("['", "[\"")
    last_away_team_matches = match['last_away_team_matches'].replace("', '", "\", \"").replace("', ", "\", ").replace(", '", ", \"").replace("']", "\"]").replace("['", "[\"")
    home_total_goals_avg_at_home_pre = float(match['home_total_goals_avg_at_home_pre'])
    away_total_goals_avg_at_away_pre = float(match['away_total_goals_avg_at_away_pre'])
    
    last_home_data = json.loads(last_home_team_matches)  # Parse the JSON string
    last_away_data = json.loads(last_away_team_matches)  # Parse the JSON string

    #filtered_comps = ["Alemanha - Bundesliga", "Argentina - Primera División", "Argentina - Primera Nacional", "Arménia - Premier League", "Ásia - AFC Champions League", "Austrália - A-League", "Áustria - 1. Liga", "Áustria - Cup", "Bélgica - Cup", "Bélgica - First Division B", "Brasil - Serie A", "Catar - QSL Cup", "Cazaquistão - Premier League", "Chile - Copa Chile", "Chile - Primera División", "Croácia - 1. HNL", "Equador - Primera B", "Escócia - FA Cup", "Eslováquia - 2. liga", "Eslováquia - Cup", "Estónia - Cup", "Europa - UEFA Champions League", "Europa - UEFA Europa League", "Finlândia - Veikkausliiga", "Finlândia - Ykkönen", "França - Coupe de France", "Gales - Premier League", "Húngria - Magyar Kupa", "Índia - I-League", "Inglaterra - FA Cup", "Inglaterra - Premier League", "Islândia - 1. Deild", "Islândia - Cup", "Islândia - Úrvalsdeild", "Israel - State Cup", "Israel - Toto Cup Ligat Al", "Itália - Coppa Italia", "Itália - Serie A", "Itália - Serie B", "Japão - Emperor Cup", "Japão - J1 League", "Lituânia - A Lyga", "Malásia - Super League", "Noruega - Eliteserien", "Noruega - NM Cupen", "Países Baixos - Eerste Divisie", "Países Baixos - KNVB Beker", "Perú - Segunda División", "Polónia - Cup", "Polónia - I Liga", "Portugal - Liga Portugal Betclic", "Portugal - Taça da Liga", "Portugal - Taça de Portugal", "República Checa - Czech Liga", "República da Irlanda - FAI Cup", "RP China - CSL", "Rússia - Cup", "Rússia - FNL", "Suíça - Challenge League", "Suíça - Schweizer Pokal", "Turquia - Cup"]
    filtered_comps = ["Argentina - Primera División", "Arménia - Premier League", "Ásia - AFC Champions League", "Austrália - A-League", "Catar - QSL Cup", "Cazaquistão - Premier League", "Chile - Copa Chile", "Escócia - FA Cup", "Eslováquia - 2. liga", "Eslováquia - Cup", "Estónia - Cup", "Europa - UEFA Champions League", "França - Coupe de France", "Húngria - Magyar Kupa", "Índia - I-League", "Inglaterra - FA Cup", "Inglaterra - Premier League", "Islândia - 1. Deild", "Islândia - Cup", "Islândia - Úrvalsdeild", "Israel - State Cup", "Israel - Toto Cup Ligat Al", "Itália - Coppa Italia", "Japão - Emperor Cup", "Lituânia - A Lyga", "Malásia - Super League", "Noruega - NM Cupen", "Países Baixos - Eerste Divisie", "Perú - Segunda División", "Polónia - Cup", "Portugal - Taça da Liga", "Portugal - Taça de Portugal", "República da Irlanda - FAI Cup", "RP China - CSL", "Rússia - Cup", "Rússia - FNL", "Suíça - Challenge League", "Suíça - Schweizer Pokal", "Turquia - Cup"]

    ### HOME conditions
    total_goals_last_home_team_matches = 0
    last_home_team_matches_iterated = 0
    last_home_team_matches_overs = 0
    for i in range(0, len(last_home_data)):
        match_result = ''
        
        if str(last_home_data[i].split('|')[2].strip()) == str(match['home_team']) and last_home_team_matches_iterated < 3:
            last_home_team_matches_iterated += 1
            if 'ET' in last_home_data[i].split('|')[3].strip():
                match_result = last_home_data[i].split('|')[3].split('ET')[0].strip()
            elif 'PG' in last_home_data[i].split('|')[3].strip():
                match_result = last_home_data[i].split('|')[3].split('PG')[0].strip()
            elif last_home_data[i].split('|')[3].strip() == '-':
                continue
            else:
                match_result = last_home_data[i].split('|')[3].strip()
            if len(match_result) > 1:
                total_goals_last_home_team_matches = total_goals_last_home_team_matches + int(match_result.split('-')[0]) + int(match_result.split('-')[1])
                if (int(match_result.split('-')[0]) + int(match_result.split('-')[1])) > 2:
                    last_home_team_matches_overs += 1


    ## HOME Team eligibility evaluation
    home_team_eligle = False
    if total_goals_last_home_team_matches >= 7 and last_home_team_matches_overs >= 2:
        home_team_eligle = True

    ### AWAY conditions
    total_goals_last_away_team_matches = 0
    total_goals_previous_away_team_match = 0
    last_away_team_matches_iterated = 0
    last_away_team_matches_overs = 0
    last_away_team_matches_scored = 0
    for i in range(0, len(last_away_data)):
        match_result = ''
        
        if str(last_away_data[i].split('|')[4].strip()) == str(match['away_team']) and last_away_team_matches_iterated < 3:
            last_away_team_matches_iterated += 1
            if 'ET' in last_away_data[i].split('|')[3].strip():
                match_result = last_away_data[i].split('|')[3].split('ET')[0].strip()
            elif 'PG' in last_away_data[i].split('|')[3].strip():
                match_result = last_away_data[i].split('|')[3].split('PG')[0].strip()
            elif last_away_data[i].split('|')[3].strip() == '-':
                continue
            else:
                match_result = last_away_data[i].split('|')[3].strip()
            if len(match_result) > 1:
                total_goals_last_away_team_matches = total_goals_last_away_team_matches + int(match_result.split('-')[0]) + int(match_result.split('-')[1])
                if (int(match_result.split('-')[0]) + int(match_result.split('-')[1])) > 2:
                    last_away_team_matches_overs += 1
                if int(match_result.split('-')[1]) > 0:
                    last_away_team_matches_scored += 1
                if last_away_team_matches_iterated == 1:
                    total_goals_previous_away_team_match = int(match_result.split('-')[0]) + int(match_result.split('-')[1])

    ## AWAY Team eligibility evaluation
    away_team_eligle = False
    if total_goals_last_away_team_matches >= 7 and last_away_team_matches_overs >= 2 and total_goals_previous_away_team_match >= 2 and last_away_team_matches_scored >= 2:
        away_team_eligle = True


    if home_team_eligle and away_team_eligle and str(match['competition']) in filtered_comps:
        logging.info(str(match['home_team']) + ' - '  + str(match['away_team']))
        # logging.info('total_goals_last_home_team_matches' + str(total_goals_last_home_team_matches))
        # logging.info('last_home_team_matches_overs' + str(last_home_team_matches_overs))
        # logging.info('total_goals_last_away_team_matches' + str(total_goals_last_away_team_matches))
        # logging.info('last_away_team_matches_overs' + str(last_away_team_matches_overs))
        # logging.info('total_goals_previous_away_team_match' + str(total_goals_previous_away_team_match))
        # logging.info('last_away_team_matches_scored' + str(last_away_team_matches_scored))
        return True
    return False


def filter_criteria_under25_match(match):
    last_home_team_matches = match['last_home_team_matches'].replace("', '", "\", \"").replace("', ", "\", ").replace(", '", ", \"").replace("']", "\"]").replace("['", "[\"")
    last_away_team_matches = match['last_away_team_matches'].replace("', '", "\", \"").replace("', ", "\", ").replace(", '", ", \"").replace("']", "\"]").replace("['", "[\"")
    home_total_goals_avg_at_home_pre = float(match['home_total_goals_avg_at_home_pre'])
    away_total_goals_avg_at_away_pre = float(match['away_total_goals_avg_at_away_pre'])
    
    last_home_data = json.loads(last_home_team_matches)  # Parse the JSON string
    last_away_data = json.loads(last_away_team_matches)  # Parse the JSON string

    filtered_comps = ["Colômbia - Primera A", "Chile - Copa Chile", "Uruguai - Primera División", "Mundo - Amigáveis de clubes", "Perú - Primera División", "Estados Unidos da América - US Open Cup", "Equador - Primera B", "Lituânia - A Lyga", "Estados Unidos da América - USL Championship", "Uruguai - Segunda División", "República da Irlanda - Premier Division", "Malásia - Super League", "Argentina - Primera Nacional", "Noruega - Eliteserien", "Argentina - Copa de la Superliga", "Finlândia - Veikkausliiga", "República da Irlanda - FAI Cup", "Colômbia - Copa Colombia", "Lituânia - Cup", "Vietname - V,League 1", "Singapura - Premier League", "Jamaica - Premier League", "Vietname - V.League 1", "Ásia - AFC Champions League", "Bielorrússia - 1. Division", "Rússia - FNL", "Roménia - Liga I", "México - Liga de Expansión MX", "Portugal - Taça da Liga", "Rússia - Cup", "Rússia - Premier League", "Portugal - Segunda Liga", "Costa Rica - Primera División", "Bélgica - First Division B", "Ucrânia - Premier League", "Eslovénia - 1, SNL", "Itália - Serie B", "Israel - Liga Leumit", "África do Sul - PSL", "Catar - Stars League", "Eslováquia - Super Liga", "África - CAF Champions League", "Algéria - Ligue 1", "Egipto - Premier League", "Grécia - Cup", "Roménia - Cupa României", "Moldávia - Divizia Națională", "Austrália - A-League", "Azerbaijão - Cup", "Suécia - Svenska Cupen", "Bulgária - Cup", "Eslováquia - Cup", "Tunísia - Ligue 1", "Algéria - Coupe Nationale", "Arábia Saudita - Pro League", "Ucrânia - Cup", "Croácia - 1. HNL", "Eslovénia - 2. SNL", "Croácia - 2. HNL", "Europa - UEFA Youth League", "Iraque - Iraqi League"]

    ### HOME TEAM RULES
    # Rule 1: Previous three home games must have ended under 2.5 goals in at least 2 of the 3.
    # Rule 2: One or more of the score lines must contain 0 goals for the home or away side.

    ### HOME conditions
    last_home_team_matches_iterated = 0
    last_home_team_matches_unders = 0
    last_score_lines_with_zero = 0 
    for i in range(0, len(last_home_data)):
        match_result = ''
        
        if str(last_home_data[i].split('|')[2].strip()) == str(match['home_team']) and last_home_team_matches_iterated < 3:
            last_home_team_matches_iterated += 1
            if 'ET' in last_home_data[i].split('|')[3].strip():
                match_result = last_home_data[i].split('|')[3].split('ET')[0].strip()
            elif 'PG' in last_home_data[i].split('|')[3].strip():
                match_result = last_home_data[i].split('|')[3].split('PG')[0].strip()
            elif last_home_data[i].split('|')[3].strip() == '-':
                continue
            else:
                match_result = last_home_data[i].split('|')[3].strip()
            if len(match_result) > 1:
                if (int(match_result.split('-')[0]) + int(match_result.split('-')[1])) < 3:
                    last_home_team_matches_unders += 1
                if int(match_result.split('-')[0]) == 0 or int(match_result.split('-')[1]) == 0:
                    last_score_lines_with_zero += 1


    ## HOME Team eligibility evaluation
    home_team_eligle = False
    if last_score_lines_with_zero >= 1 and last_home_team_matches_unders >= 2:
        home_team_eligle = True


    ### AWAY TEAM RULES
    # Rule 3: Last three away games must be UNDER 2.5 goals in at least 2 or 3 of the 3.
    # Rule 4: The AWAY side must not have scored in at least 1 of the last 3 away games.


    ### AWAY conditions
    last_away_team_matches_iterated = 0
    last_away_team_matches_unders = 0
    last_away_team_matches_scored = 0
    for i in range(0, len(last_away_data)):
        match_result = ''
        
        if str(last_away_data[i].split('|')[4].strip()) == str(match['away_team']) and last_away_team_matches_iterated < 3:
            last_away_team_matches_iterated += 1
            if 'ET' in last_away_data[i].split('|')[3].strip():
                match_result = last_away_data[i].split('|')[3].split('ET')[0].strip()
            elif 'PG' in last_away_data[i].split('|')[3].strip():
                match_result = last_away_data[i].split('|')[3].split('PG')[0].strip()
            elif last_away_data[i].split('|')[3].strip() == '-':
                continue
            else:
                match_result = last_away_data[i].split('|')[3].strip()
            if len(match_result) > 1:
                if (int(match_result.split('-')[0]) + int(match_result.split('-')[1])) < 3:
                    last_away_team_matches_unders += 1
                if int(match_result.split('-')[1]) > 0:
                    last_away_team_matches_scored += 1

    ## AWAY Team eligibility evaluation
    away_team_eligle = False
    if  last_away_team_matches_unders >= 2 and last_away_team_matches_scored <= 2:
        away_team_eligle = True


    if home_team_eligle and away_team_eligle and str(match['competition']) in filtered_comps:
        logging.info(str(match['home_team']) + ' - '  + str(match['away_team']))
        return True
    return False


@app.route('/database/insert-new-matches', methods=['POST'])
def btts_get_next_matches():
    try:
        matchesToBet = []
        for d in range(1,32):
            matchesLinks = aDaScrappings.getAdaMatchesLinks("https://www.academiadasapostas.com/stats/livescores/2020/08/" + str("%02d" % d))
            for element in matchesLinks:
                try:
                    match = aDaScrappings.getAdaMatchesStats(element)
                    if len(match) > 0:
                        aDaScrappings.insertMatchInDB(match[0])
                    # if filter_criteria_btts_match(match[0]):
                    #     logging.info(match[0])
                    #    matchesToBet.append(match[0])
                    #break
                except Exception as e:
                    logging.info(e)
                    exc_type, exc_obj, exc_tb = sys.exc_info()
                    fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                    logging.info(exc_type, fname, exc_tb.tb_lineno)
                    continue
        return matchesToBet
    except Exception as e:
        logging.info(e)
        exc_type, exc_obj, exc_tb = sys.exc_info()
        fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
        logging.info(exc_type, fname, exc_tb.tb_lineno)
        return jsonify({'error': str(e)})

def filter_criteria_btts_match(match):
    h2h_matches_json = match['h2h_matches'].replace("', '", "\", \"").replace("', ", "\", ").replace(", '", ", \"").replace("']", "\"]").replace("['", "[\"")
    last_home_team_matches = match['last_home_team_matches'].replace("', '", "\", \"").replace("', ", "\", ").replace(", '", ", \"").replace("']", "\"]").replace("['", "[\"")
    last_away_team_matches = match['last_away_team_matches'].replace("', '", "\", \"").replace("', ", "\", ").replace(", '", ", \"").replace("']", "\"]").replace("['", "[\"")
    home_total_goals_avg_at_home_pre = float(match['home_total_goals_avg_at_home_pre'])
    away_total_goals_avg_at_away_pre = float(match['away_total_goals_avg_at_away_pre'])
    if h2h_matches_json:  # Check if the JSON string is not empty/None
        h2h_data = json.loads(h2h_matches_json)  # Parse the JSON string
        last_home_data = json.loads(last_home_team_matches)  # Parse the JSON string
        last_away_data = json.loads(last_away_team_matches)  # Parse the JSON string

        bttsLastStreak = bttsOneHalf.filterMatchesByBttsCondition(h2h_data)
        btts_streak_length = int(bttsLastStreak.split('/')[1])
        btts_streak_value = int(bttsLastStreak.split('/')[0])

        overLastStreak = bttsOneHalf.filterMatchesByOverCondition(h2h_data)
        over_streak_length = int(overLastStreak.split('/')[1])
        over_streak_value = int(overLastStreak.split('/')[0])

        home_bttsLastStreak = bttsOneHalf.filterMatchesByBttsCondition(last_home_data)
        home_btts_streak_length = int(home_bttsLastStreak.split('/')[1])
        home_btts_streak_value = int(home_bttsLastStreak.split('/')[0])

        home_overLastStreak = bttsOneHalf.filterMatchesByOverCondition(last_home_data)
        home_over_streak_length = int(home_overLastStreak.split('/')[1])
        home_over_streak_value = int(home_overLastStreak.split('/')[0])

        away_bttsLastStreak = bttsOneHalf.filterMatchesByBttsCondition(last_away_data)
        away_btts_streak_length = int(away_bttsLastStreak.split('/')[1])
        away_btts_streak_value = int(away_bttsLastStreak.split('/')[0])

        away_overLastStreak = bttsOneHalf.filterMatchesByOverCondition(last_away_data)
        away_over_streak_length = int(away_overLastStreak.split('/')[1])
        away_over_streak_value = int(away_overLastStreak.split('/')[0])

        teams_goals_avg = float((home_total_goals_avg_at_home_pre + away_total_goals_avg_at_away_pre) / 2)

        if teams_goals_avg >= 3.5 and home_total_goals_avg_at_home_pre >= 0 and away_total_goals_avg_at_away_pre >= 0 and (btts_streak_length >= 5 and float(btts_streak_value/btts_streak_length) >= 0.75) and (over_streak_length >= 5 and float(over_streak_value/over_streak_length) >= 0.75) and ( (home_btts_streak_length >= 5 and float(home_btts_streak_value/home_btts_streak_length) >= 0.75) and (home_over_streak_length >= 5 and float(home_over_streak_value/home_over_streak_length) >= 0.75) or (away_btts_streak_length >= 5 and float(away_btts_streak_value/away_btts_streak_length) >= 0.75) and (away_over_streak_length >= 5 and float(away_over_streak_value/away_over_streak_length) >= 0.75) ):
            return True
    return False
            

@app.route('/btts-one-half/matches-from-database', methods=['GET'])
def btts_get_matches_from_database():
    return_list = []
    results = []
    for j in range(8, 13):
        try:
            for i in range(1, 32):
                date = "2020-" + str("%02d" % j) + "-" + str("%02d" % i)
                results += (bttsOneHalf.getBTTSMatchesByDateFromDB(date))

            # num_greens_over25 = 0
            # num_greens_btts1h = 0
            # for m in results:
            #     if ((int(m['05. ft_result'].split('-')[0]) + int(m['05. ft_result'].split('-')[1])) > 2):
            #         num_greens_over25 += 1
            #     if len(m['06. ht_result']) > 0 and bttsOneHalf.evalute_btts_one_half_result(m):
            #         num_greens_btts1h += 1

            # simulation = {}
            # #simulation['matches'] = results
            # simulation['month'] = j
            # simulation['num_greens_over25'] = num_greens_over25
            # simulation['num_greens_btts1h'] = num_greens_btts1h
            # simulation['num_bets'] = len(results)
            # if len(results) > 0:
            #     simulation['success_o25'] = float(num_greens_over25/len(results))
            #     simulation['success_btts1h'] = float(num_greens_btts1h/len(results))
            # return_list.append(simulation)

        except Exception as e:
            logging.info(e)
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            logging.info(exc_type, fname, exc_tb.tb_lineno)
            continue

    return results


@app.route('/over-25/matches-from-database', methods=['GET'])
def over25_get_matches_from_database():
    return_list = []
    results = []
    for j in range(11, 12):
        try:
            for i in range(1, 5):
                date = "2025-" + str("%02d" % j) + "-" + str("%02d" % i)
                results += (bttsOneHalf.getOVERMatchesByDateFromDB(date))

            # num_greens_over25 = 0
            # num_greens_btts1h = 0
            # for m in results:
            #     if ((int(m['05. ft_result'].split('-')[0]) + int(m['05. ft_result'].split('-')[1])) > 2):
            #         num_greens_over25 += 1
            #     if len(m['06. ht_result']) > 0 and bttsOneHalf.evalute_btts_one_half_result(m):
            #         num_greens_btts1h += 1

            # simulation = {}
            # #simulation['matches'] = results
            # simulation['month'] = j
            # simulation['num_greens_over25'] = num_greens_over25
            # simulation['num_greens_btts1h'] = num_greens_btts1h
            # simulation['num_bets'] = len(results)
            # if len(results) > 0:
            #     simulation['success_o25'] = float(num_greens_over25/len(results))
            #     simulation['success_btts1h'] = float(num_greens_btts1h/len(results))
            # return_list.append(simulation)

        except Exception as e:
            logging.info(e)
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            logging.info(exc_type, fname, exc_tb.tb_lineno)
            continue

    return results

@app.route('/under-25/matches-from-database', methods=['GET'])
def under25_get_matches_from_database():
    return_list = []
    results = []
    for j in range(11, 12):
        try:
            for i in range(1, 5):
                date = "2025-" + str("%02d" % j) + "-" + str("%02d" % i)
                results += (bttsOneHalf.getUNDERMatchesByDateFromDB(date))

            # num_greens_over25 = 0
            # num_greens_btts1h = 0
            # for m in results:
            #     if ((int(m['05. ft_result'].split('-')[0]) + int(m['05. ft_result'].split('-')[1])) > 2):
            #         num_greens_over25 += 1
            #     if len(m['06. ht_result']) > 0 and bttsOneHalf.evalute_btts_one_half_result(m):
            #         num_greens_btts1h += 1

            # simulation = {}
            # #simulation['matches'] = results
            # simulation['month'] = j
            # simulation['num_greens_over25'] = num_greens_over25
            # simulation['num_greens_btts1h'] = num_greens_btts1h
            # simulation['num_bets'] = len(results)
            # if len(results) > 0:
            #     simulation['success_o25'] = float(num_greens_over25/len(results))
            #     simulation['success_btts1h'] = float(num_greens_btts1h/len(results))
            # return_list.append(simulation)

        except Exception as e:
            logging.info(e)
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            logging.info(exc_type, fname, exc_tb.tb_lineno)
            continue

    return results

@app.route('/update-matches-from-database', methods=['POST'])
def update_matches_from_database():
    aDaScrappings.updateOddsInDBMatches()
    return 'ok'

if __name__ == '__main__':
    logging.info("scrapper service is running...")
    app.run(host="0.0.0.0", port=8000, debug=True, threaded=True)

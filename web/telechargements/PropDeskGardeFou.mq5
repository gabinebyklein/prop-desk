//+------------------------------------------------------------------+
//| PropDeskGardeFou.mq5 : le garde-fou d'un compte de prop firm      |
//| (il recopie aussi le compte comme PropDeskPont : un seul programme)|
//|                                                                  |
//| Il ne prend JAMAIS de position. Il ferme les positions et annule  |
//| les ordres en attente, puis referme toute nouvelle position :     |
//|  - pour la journée, quand la perte du jour atteint ArretJourPart % |
//|    de la perte du jour autorisée par la firme ;                   |
//|  - pour de bon, quand il reste moins de CoussinMax avant la perte  |
//|    maximale (le plancher).                                        |
//| Il ferme aussi une position sans stop après GraceSecondes, et une  |
//| position dont le stop ferait passer le compte sous ces limites.    |
//|                                                                  |
//| Le trading algorithmique doit être ACTIVÉ, sinon il ne peut rien  |
//| fermer (il l'affiche sur le graphique).                           |
//| Le blocage définitif se lève en supprimant la variable globale     |
//| PD_GF_BLOQUE (F3 dans MT5).                                       |
//+------------------------------------------------------------------+
#property copyright "Prop Desk"
#property version   "1.01"
#property description "Garde-fou : ferme et bloque avant la perte du jour ou la perte maximale. Ne prend jamais de position."
#include <Trade\Trade.mqh>

input double PerteMaxPct   = 10.0;   // perte maximale de la firme, en % de la taille du compte
input double PerteJourPct  = 5.0;    // perte du jour de la firme, en % de la taille du compte
input double ArretJourPart = 50.0;   // couper la journée à cette part de la perte du jour (%)
input double CoussinMax    = 100.0;  // tout couper quand il reste moins que ça avant le plancher
input double TailleCompte  = 0.0;    // 0 = premier dépôt de l'historique
input bool   ExigerStop    = true;   // fermer une position restée sans stop
input int    GraceSecondes = 30;     // délai pour poser le stop après l'entrée
input bool   RisqueCouvert = true;   // fermer une position dont le stop ferait passer sous les limites
input bool   ExporterCompte = true;  // recopier aussi le compte pour « Mon challenge » (comme PropDeskPont)
input datetime Depuis      = D'2000.01.01 00:00'; // début de l'historique exporté

//--- recopie du compte : même code que PropDeskPont.mq5
const string FICHIER = "propdesk_compte.json";
const string TEMPO   = "propdesk_compte.tmp";

string Txt(string s)
  {
   StringReplace(s, "\\", "\\\\");
   StringReplace(s, "\"", "\\\"");
   return "\"" + s + "\"";
  }

string Nb(double v, int d = 2) { return DoubleToString(v, d); }

string Date(datetime t) { return Txt(TimeToString(t, TIME_DATE | TIME_SECONDS)); }

//--- risque en devise du compte entre le prix d'entrée et le stop (0 si pas de stop)
double Risque(string sym, long type_deal, double volume, double prix, double sl)
  {
   if(sl <= 0.0 || volume <= 0.0)
      return 0.0;
   ENUM_ORDER_TYPE t = (type_deal == DEAL_TYPE_BUY) ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   double p = 0.0;
   if(!OrderCalcProfit(t, sym, volume, prix, sl, p))
      return 0.0;
   return MathAbs(p);
  }

void Exporter()
  {
   if(AccountInfoInteger(ACCOUNT_LOGIN) == 0 || AccountInfoDouble(ACCOUNT_BALANCE) <= 0)
      return;                                         // pas connecté : on garde le dernier export
   if(!HistorySelect(Depuis, TimeCurrent() + 86400))
      return;
   string s = "{";
   s += "\"version\":1,";
   s += "\"genere\":" + Date(TimeCurrent()) + ",";
   s += "\"genere_gmt\":" + Date(TimeGMT()) + ",";
   s += "\"serveur\":" + Txt(AccountInfoString(ACCOUNT_SERVER)) + ",";
   s += "\"societe\":" + Txt(AccountInfoString(ACCOUNT_COMPANY)) + ",";
   s += "\"devise\":" + Txt(AccountInfoString(ACCOUNT_CURRENCY)) + ",";
   s += "\"solde\":" + Nb(AccountInfoDouble(ACCOUNT_BALANCE)) + ",";
   s += "\"equity\":" + Nb(AccountInfoDouble(ACCOUNT_EQUITY)) + ",";

   //--- positions ouvertes
   s += "\"positions\":[";
   int n = PositionsTotal();
   for(int i = 0; i < n; i++)
     {
      ulong tk = PositionGetTicket(i);
      if(tk == 0)
         continue;
      if(StringGetCharacter(s, StringLen(s) - 1) != '[')
         s += ",";
      s += "{\"id\":" + IntegerToString((long)PositionGetInteger(POSITION_IDENTIFIER));
      s += ",\"symbole\":" + Txt(PositionGetString(POSITION_SYMBOL));
      s += ",\"sens\":" + IntegerToString(PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1);
      s += ",\"volume\":" + Nb(PositionGetDouble(POSITION_VOLUME));
      s += ",\"prix\":" + Nb(PositionGetDouble(POSITION_PRICE_OPEN), 5);
      s += ",\"sl\":" + Nb(PositionGetDouble(POSITION_SL), 5);
      s += ",\"tp\":" + Nb(PositionGetDouble(POSITION_TP), 5);
      s += ",\"flottant\":" + Nb(PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP));
      s += ",\"ouverture\":" + Date((datetime)PositionGetInteger(POSITION_TIME)) + "}";
     }
   s += "],";

   //--- opérations : dépôts, entrées et sorties
   s += "\"operations\":[";
   int m = HistoryDealsTotal();
   bool premier = true;
   for(int i = 0; i < m; i++)
     {
      ulong d = HistoryDealGetTicket(i);
      if(d == 0)
         continue;
      long type = HistoryDealGetInteger(d, DEAL_TYPE);
      long entree = HistoryDealGetInteger(d, DEAL_ENTRY);
      string sym = HistoryDealGetString(d, DEAL_SYMBOL);
      double vol = HistoryDealGetDouble(d, DEAL_VOLUME), prix = HistoryDealGetDouble(d, DEAL_PRICE);
      double sl = HistoryDealGetDouble(d, DEAL_SL);
      string genre = "autre";
      if(type == DEAL_TYPE_BALANCE)
         genre = "solde";
      else
         if(type == DEAL_TYPE_BUY || type == DEAL_TYPE_SELL)
            genre = (entree == DEAL_ENTRY_IN) ? "entree" : (entree == DEAL_ENTRY_OUT || entree == DEAL_ENTRY_OUT_BY) ? "sortie" : "retournement";
      if(!premier)
         s += ",";
      premier = false;
      s += "{\"genre\":" + Txt(genre);
      s += ",\"position\":" + IntegerToString((long)HistoryDealGetInteger(d, DEAL_POSITION_ID));
      s += ",\"temps\":" + Date((datetime)HistoryDealGetInteger(d, DEAL_TIME));
      s += ",\"symbole\":" + Txt(sym);
      s += ",\"sens\":" + IntegerToString(type == DEAL_TYPE_BUY ? 1 : type == DEAL_TYPE_SELL ? -1 : 0);
      s += ",\"volume\":" + Nb(vol);
      s += ",\"prix\":" + Nb(prix, 5);
      s += ",\"sl\":" + Nb(sl, 5);
      s += ",\"risque\":" + Nb(genre == "entree" ? Risque(sym, type, vol, prix, sl) : 0.0);
      s += ",\"profit\":" + Nb(HistoryDealGetDouble(d, DEAL_PROFIT));
      s += ",\"commission\":" + Nb(HistoryDealGetDouble(d, DEAL_COMMISSION));
      s += ",\"swap\":" + Nb(HistoryDealGetDouble(d, DEAL_SWAP));
      s += ",\"frais\":" + Nb(HistoryDealGetDouble(d, DEAL_FEE)) + "}";
     }
   s += "]}";

   int h = FileOpen(TEMPO, FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(h == INVALID_HANDLE)
     {
      Print("Prop Desk : écriture impossible (", GetLastError(), ")");
      return;
     }
   FileWriteString(h, s);
   FileClose(h);
   if(!FileMove(TEMPO, FILE_COMMON, FICHIER, FILE_COMMON | FILE_REWRITE))
      Print("Prop Desk : renommage impossible (", GetLastError(), ")");
  }


CTrade   trade;
double   taille = 0, plancher = 0, perteJour = 0, debutJour = 0;
datetime jourCourant = 0;
bool     bloqueJour = false, bloqueTout = false;
string   raison = "";
const string GV_TOUT = "PD_GF_BLOQUE_DEF", GV_JOUR = "PD_GF_JOUR_V2";
long     loginInit = 0;

//--- rien n'est jugé tant que le compte n'est pas connecté et son historique chargé
bool Pret() { return AccountInfoInteger(ACCOUNT_LOGIN) > 0 && TerminalInfoInteger(TERMINAL_CONNECTED) && AccountInfoDouble(ACCOUNT_BALANCE) > 0; }

datetime DebutDuJour(datetime t) { return t - (t % 86400); }

double NetDeal(ulong d)
  {
   return HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_COMMISSION)
          + HistoryDealGetDouble(d, DEAL_SWAP) + HistoryDealGetDouble(d, DEAL_FEE);
  }

void Initialiser()
  {
   taille = TailleCompte;
   if(taille <= 0 && HistorySelect(0, TimeCurrent() + 86400))
      for(int i = 0; i < HistoryDealsTotal(); i++)
        {
         ulong d = HistoryDealGetTicket(i);
         if(d > 0 && HistoryDealGetInteger(d, DEAL_TYPE) == DEAL_TYPE_BALANCE)
           { taille = HistoryDealGetDouble(d, DEAL_PROFIT); break; }
        }
   loginInit = AccountInfoInteger(ACCOUNT_LOGIN);
   if(taille <= 0)
      return;                                         // historique pas encore chargé : on réessaiera
   plancher  = taille * (1.0 - PerteMaxPct / 100.0);
   perteJour = taille * PerteJourPct / 100.0;
   NouveauJour(true);
   Print(StringFormat("Garde-fou prêt : taille %.2f, plancher %.2f, début du jour %.2f, coupure du jour à %.2f", taille, plancher, debutJour, debutJour - ArretJourPart / 100.0 * perteJour));
   bloqueTout = GlobalVariableCheck(GV_TOUT);
   if(bloqueTout)
      raison = "blocage définitif enregistré (marge sous le coussin)";
  }

//--- solde au début de la journée du serveur (FTMO : minuit, heure de Prague)
void NouveauJour(bool init)
  {
   datetime j = DebutDuJour(TimeCurrent());
   if(!init && j == jourCourant)
      return;
   jourCourant = j;
   double fait = 0;
   if(HistorySelect(j, TimeCurrent() + 86400))
      for(int i = 0; i < HistoryDealsTotal(); i++)
        {
         ulong d = HistoryDealGetTicket(i);
         if(d > 0 && HistoryDealGetInteger(d, DEAL_TYPE) != DEAL_TYPE_BALANCE)
            fait += NetDeal(d);
        }
   debutJour = AccountInfoDouble(ACCOUNT_BALANCE) - fait;
   bloqueJour = GlobalVariableCheck(GV_JOUR) && (datetime)GlobalVariableGet(GV_JOUR) == jourCourant;
   if(!bloqueJour && !bloqueTout)
      raison = "";
  }

double PerteAuStop(ulong ticket)
  {
   if(!PositionSelectByTicket(ticket))
      return 0;
   double sl = PositionGetDouble(POSITION_SL);
   if(sl <= 0)
      return 0;
   ENUM_ORDER_TYPE t = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   double p = 0;
   if(!OrderCalcProfit(t, PositionGetString(POSITION_SYMBOL), PositionGetDouble(POSITION_VOLUME), PositionGetDouble(POSITION_PRICE_OPEN), sl, p))
      return 0;
   return p + PositionGetDouble(POSITION_SWAP);         // négatif si le stop est en perte
  }

void Fermer(ulong ticket, string pourquoi)
  {
   if(!PositionSelectByTicket(ticket))
      return;
   trade.SetTypeFillingBySymbol(PositionGetString(POSITION_SYMBOL));
   if(trade.PositionClose(ticket, 50))
      Print("Garde-fou : position ", ticket, " fermée (", pourquoi, ")");
   else
      Print("Garde-fou : fermeture impossible de ", ticket, " (", trade.ResultRetcodeDescription(), ")");
  }

void ToutFermer(string pourquoi)
  {
   static ulong dernier = 0;                           // une tentative toutes les 2 s au plus (marché fermé)
   if(GetTickCount64() - dernier < 2000)
      return;
   dernier = GetTickCount64();
   for(int i = OrdersTotal() - 1; i >= 0; i--)
     {
      ulong o = OrderGetTicket(i);
      if(o > 0 && trade.OrderDelete(o))
         Print("Garde-fou : ordre ", o, " annulé (", pourquoi, ")");
     }
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong t = PositionGetTicket(i);
      if(t > 0)
         Fermer(t, pourquoi);
     }
  }

void Surveiller()
  {
   if(!Pret())
     { Comment("GARDE-FOU PROP DESK  EN ATTENTE\nPas connecté au compte : rien n'est surveillé."); return; }
   if(taille <= 0 || AccountInfoInteger(ACCOUNT_LOGIN) != loginInit)
      Initialiser();
   if(taille <= 0)
     { Comment("GARDE-FOU PROP DESK  EN ATTENTE\nHistorique du compte en cours de chargement (premier dépôt introuvable)."); return; }
   NouveauJour(false);
   double eq = AccountInfoDouble(ACCOUNT_EQUITY), bal = AccountInfoDouble(ACCOUNT_BALANCE);
   double limiteJour = debutJour - ArretJourPart / 100.0 * perteJour;
   if(!bloqueTout && eq - plancher <= CoussinMax)
     {
      bloqueTout = true;
      GlobalVariableSet(GV_TOUT, (double)TimeCurrent());
      raison = StringFormat("il reste %.2f avant le plancher (coussin %.2f)", eq - plancher, CoussinMax);
     }
   if(!bloqueJour && eq <= limiteJour)
     {
      bloqueJour = true;
      GlobalVariableSet(GV_JOUR, (double)jourCourant);
      raison = StringFormat("perte du jour %.2f, arrêt à %.0f %% de %.2f", debutJour - eq, ArretJourPart, perteJour);
     }
   if(bloqueTout || bloqueJour)
     {
      if(PositionsTotal() > 0 || OrdersTotal() > 0)
         ToutFermer(raison);
     }
   else
     {
      double pire = bal;                                  // solde si tous les stops sont touchés
      ulong  dernier = 0;
      datetime tDernier = 0;
      for(int i = 0; i < PositionsTotal(); i++)
        {
         ulong t = PositionGetTicket(i);
         if(t == 0)
            continue;
         datetime ouv = (datetime)PositionGetInteger(POSITION_TIME);
         if(ExigerStop && PositionGetDouble(POSITION_SL) <= 0 && TimeCurrent() - ouv > GraceSecondes)
           {
            Fermer(t, "position sans stop");
            continue;
           }
         pire += PerteAuStop(t);
         if(ouv >= tDernier)
           { tDernier = ouv; dernier = t; }
        }
      double limite = MathMax(plancher + CoussinMax, limiteJour);
      if(RisqueCouvert && dernier > 0 && pire < limite)
         Fermer(dernier, StringFormat("aux stops, le compte tomberait à %.2f, sous la limite %.2f", pire, limite));
     }
   bool algo = (bool)TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) && (bool)MQLInfoInteger(MQL_TRADE_ALLOWED);
   Comment(StringFormat("GARDE-FOU PROP DESK  %s\n%s"
                        "Plancher %.2f · marge %.2f (coussin %.2f)\n"
                        "Début du jour %.2f · perte du jour %.2f / arrêt à %.2f\n%s",
                        bloqueTout ? "BLOQUÉ (définitif)" : bloqueJour ? "BLOQUÉ jusqu'à demain" : "ACTIF",
                        algo ? "" : "!!! ACTIVER LE TRADING ALGORITHMIQUE, sinon rien ne peut être fermé !!!\n",
                        plancher, eq - plancher, CoussinMax, debutJour, MathMax(0, debutJour - eq), debutJour - limiteJour, raison));
  }

int OnInit()
  {
   trade.SetDeviationInPoints(50);
   trade.SetAsyncMode(false);
   GlobalVariableDel("PD_GF_BLOQUE");                 // anciens noms (version 1.00, blocages possibles hors connexion)
   GlobalVariableDel("PD_GF_JOUR");
   if(Pret())
      Initialiser();
   EventSetMillisecondTimer(500);
   Print(StringFormat("Garde-fou actif : taille %.2f, plancher %.2f, perte du jour %.2f, arrêt à %.0f %%", taille, plancher, perteJour, ArretJourPart));
   Surveiller();
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int r) { EventKillTimer(); Comment(""); }
void OnTimer()
  {
   static int n = 0;
   Surveiller();
   if(ExporterCompte && (n++ % 60) == 0)          // toutes les 30 s
      Exporter();
  }
void OnTick() { Surveiller(); }
void OnTradeTransaction(const MqlTradeTransaction &t, const MqlTradeRequest &q, const MqlTradeResult &r)
  {
   Surveiller();
   if(ExporterCompte && t.type == TRADE_TRANSACTION_DEAL_ADD)
      Exporter();
  }
//+------------------------------------------------------------------+

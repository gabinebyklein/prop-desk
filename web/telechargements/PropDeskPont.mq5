//+------------------------------------------------------------------+
//| PropDeskPont.mq5 : le pont entre MT5 et Prop Desk                |
//|                                                                  |
//| LECTURE SEULE : ce programme ne passe, ne modifie et ne ferme     |
//| aucun ordre. Il recopie l'état du compte et l'historique des      |
//| trades dans un fichier, toutes les 30 secondes :                  |
//|   Fichiers communs de MT5 / propdesk_compte.json                  |
//| Rien n'est envoyé sur Internet. Le mot de passe ne sort pas de MT5.|
//|                                                                  |
//| Installation : MT5 > Fichier > Ouvrir le dossier des données >    |
//| MQL5 > Experts, y copier ce fichier, l'ouvrir dans MetaEditor,    |
//| Compiler (F7), puis le glisser sur n'importe quel graphique.      |
//+------------------------------------------------------------------+
#property copyright "Prop Desk"
#property version   "1.00"
#property description "Lecture seule : recopie le compte et les trades dans propdesk_compte.json (fichiers communs)."

input int      Intervalle = 30;                     // secondes entre deux écritures
input datetime Depuis     = D'2000.01.01 00:00';    // début de l'historique exporté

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

void Ecrire()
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

int OnInit()
  {
   EventSetTimer(MathMax(5, Intervalle));
   Ecrire();
   Print("Prop Desk : pont en lecture seule actif, fichier commun ", FICHIER);
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int raison) { EventKillTimer(); }

void OnTimer() { Ecrire(); }

void OnTradeTransaction(const MqlTradeTransaction &t, const MqlTradeRequest &r, const MqlTradeResult &res)
  {
   if(t.type == TRADE_TRANSACTION_DEAL_ADD)
      Ecrire();
  }
//+------------------------------------------------------------------+

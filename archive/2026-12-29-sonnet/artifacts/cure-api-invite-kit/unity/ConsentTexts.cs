// Single source of truth for the consent screen wording.
// When you change any sentence that changes what the player agrees to, bump Version here AND
// CONSENT_VERSION in server/invite_server.py. The server then refuses old clients ("consent_outdated").
namespace CureApi
{
    public static class ConsentTexts
    {
        public const int Version = 1;

        public const string Title = "入場の前に、確認させてください";
        public const string Lead = "このサロンは、あなたの許可がないものを集めません。";

        public const string SavedHeading = "保存するもの";
        public static readonly string[] Saved =
        {
            "あなたが入力した招待コード(使用済みの記録として)",
            "この端末(アプリ・ブラウザ)だけのランダムなID(固有番号ではありません)",
            "あなたの同意の選択(年齢の申告を含む)",
            "接続の記録(IPアドレスと日時。不正アクセスを防ぐため)",
        };

        public const string NotCollectedHeading = "集めないもの";
        public static readonly string[] NotCollected =
        {
            "ほかのアプリやサイトのCookie",
            "広告ID、連絡先、位置情報",
            "あなたの購入履歴(連携を自分で選んだ場合を除く)",
        };

        public const string TermsLabel = "利用規約とプライバシーの説明に同意します(必須)";
        public const string AnalyticsLabel = "遊びやすさの改善のため、匿名の操作ログを送ってもよい(任意)";
        public const string AgeLabel = "18歳以上です";   // show this row only for adult-rated sub-stories

        public const string RightsNote = "アカウントは、設定からいつでも削除できます。削除すると、サーバーのデータも消えます。";
        public const string EnterButton = "入場する";
        public const string CancelButton = "やめておく";

        // Shown after a failure. Same text for every reason except those the player can fix.
        public const string ErrConsent = "利用規約への同意が必要です。";
        public const string ErrOutdated = "同意の内容が更新されました。アプリを最新にして、もう一度お試しください。";
        public const string ErrTooMany = "試行が多すぎます。しばらく待ってください。";
        public const string ErrNetwork = "通信できませんでした。電波を確認してください。";
        public const string ErrInvalid = "コードが無効か、期限が切れています。";
    }

    // Wording for the settings screen. Keep it consistent with the privacy policy (section 9).
    public static class AccountTexts
    {
        public const string DeleteButton = "アカウントを削除する";

        public const string ConfirmTitle = "アカウントを削除しますか?";
        public const string ConfirmBody =
            "サーバーにあるあなたのアカウント情報が消えます。\n" +
            "使った招待コードは、もう一度使うことはできません。\n" +
            "この操作は元に戻せません。";
        public const string ConfirmCheck = "内容を理解しました";
        public const string ConfirmDelete = "削除する";
        public const string ConfirmCancel = "やめておく";

        public const string Working = "削除しています...";
        public const string Done = "削除しました。ご利用ありがとうございました。";
        public const string NoSession = "この端末には、削除するアカウントがありません。";
        public const string Expired =
            "ログインの有効期限が切れているため、アプリからは削除できません。\n" +
            "プライバシーポリシーに記載の窓口へ、削除をご依頼ください。";
        public const string NetworkError = "通信できませんでした。何も削除されていません。電波を確認して、もう一度お試しください。";
    }
}

import ManageSearchIcon from '@mui/icons-material/ManageSearch'
import PublicIcon from '@mui/icons-material/Public'

// アイコンに表示する情報をまとめる
export const iconConstants = {
  rag: {
    title: 'RAGの有効化',
    description:
      'エレファントカシマシに関連するベクトルデータベースを検索し、関連情報を参照して回答を生成します。',
    icon: ManageSearchIcon,
  },
  webSearch: {
    title: 'Web検索の有効化',
    description: 'Web検索を実行し、最新の情報を参照して回答を生成します。',
    icon: PublicIcon,
  },
}

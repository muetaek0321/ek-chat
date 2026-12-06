'use client'

import { useState, useEffect, useRef, useCallback } from 'react'
import Stack from '@mui/material/Stack'
import Box from '@mui/material/Box'
import IconButton from '@mui/material/IconButton'
import ChevronLeftIcon from '@mui/icons-material/ChevronLeft'
import MenuIcon from '@mui/icons-material/Menu'
import HelpIcon from '@mui/icons-material/Help'

import SwitchPageButton from '@components/SwitchPageButton'
import NewChatButton from './NewChatButton'
import SettingButton from './SettingButton'
import ChatList from './ChatList'
import ChatContentUser from './ChatContentUser'
import ChatContentAssistant from './ChatContentAssistant'
import UserInput from './ChatInput/UserInput'
import { ApiResponse, getRequest, putRequest } from '@lib/fetchData'
import { ChatInfo, ChatMessage } from './chat-types'

export default function Chat() {
  const chatListWidth = 250
  const collapsedWidth = 48

  const [isRunning, setIsRunning] = useState<boolean>(false)
  const [isSidebarOpen, setIsSidebarOpen] = useState<boolean>(true)

  const [chatInfoList, setChatInfoList] = useState<ChatInfo[]>([])
  const [chatHistory, setChatHistory] = useState<ChatMessage[]>([])
  const [selectedChatId, setSelectedChatId] = useState<string>('')

  // サイドバーの開閉切り替え
  const toggleSidebar = () => {
    setIsSidebarOpen((prev) => !prev)
  }

  // 現在のサイドバー幅
  const currentSidebarWidth = isSidebarOpen ? chatListWidth : collapsedWidth

  const isInitialized = useRef(true)

  // チャット履歴の取得
  const getChatHistory = useCallback(
    async (chatId: string) => {
      const query = new URLSearchParams({
        chatId: chatId,
      }).toString()
      await getRequest<ChatMessage[]>(`/chat/history?${query}`)
        .then((res: ApiResponse<ChatMessage[]>) => {
          if (res.success && res.data !== undefined) {
            setChatHistory(res.data)
            setSelectedChatId(chatId)
          } else {
            alert('チャット履歴の取得に失敗しました。')
            console.log('Error:', res.error)
          }
        })
        .catch((err) => console.log('Error:', err))
    },
    [setChatHistory],
  )

  // 新しいチャットの作成
  const createNewChat = useCallback(async () => {
    // 新しいチャットの作成APIを呼び出し
    await putRequest<ChatInfo>('/chat/new')
      .then((res: ApiResponse<ChatInfo>) => {
        if (res.success && res.data !== undefined) {
          const newChatInfo = res.data
          getChatHistory(newChatInfo.chatId)
          // 既に空のチャットが存在しない場合のみからのチャットを追加
          if (!chatInfoList.some((chat) => chat.chatId === 'new')) {
            setChatInfoList((prev) => [...prev, newChatInfo])
          }
        } else {
          alert('新しいチャットの作成に失敗しました。')
          console.log('Error:', res.error)
        }
      })
      .catch((err) => console.log('Error:', err))
  }, [chatInfoList, getChatHistory])

  // アプリ立ち上げ時に保存済みチャットの情報の取得
  const getChatInfoList = useCallback(async () => {
    await getRequest<ChatInfo[]>('/chat/init')
      .then((res: ApiResponse<ChatInfo[]>) => {
        if (res.success && res.data !== undefined) {
          const chatInfoList = res.data
          if (chatInfoList.length === 0) {
            createNewChat()
          } else {
            setChatInfoList(chatInfoList)
            getChatHistory(chatInfoList[0].chatId)
          }
        } else {
          alert('チャット情報の取得に失敗しました。')
          console.log('Error:', res.error)
        }
      })
      .catch((err) => console.log('Error:', err))
  }, [createNewChat, getChatHistory])

  // 立ち上げ時にチャット一覧の初期化
  useEffect(() => {
    if (isInitialized.current) {
      isInitialized.current = false
      getChatInfoList()
    }
  }, [getChatInfoList])

  return (
    <Stack direction="row" sx={{ height: '100vh' }}>
      {/* サイドバー（新規作成、設定、チャット一覧） */}
      <Box
        sx={{
          width: currentSidebarWidth,
          minWidth: currentSidebarWidth,
          borderRight: 1,
          borderColor: 'divider',
          transition: 'width 0.3s ease, min-width 0.3s ease',
          overflow: 'hidden',
          display: 'flex',
          flexDirection: 'column',
        }}
      >
        {/* サイドバー閉じる/開くボタンとマニュアルボタン（マニュアルは左端表示） */}
        <Box
          sx={{
            display: 'flex',
            justifyContent: isSidebarOpen ? 'space-between' : 'center',
            p: 0.5,
          }}
        >
          {/* 操作マニュアルを別タブで開く（サイドバーが開いている間のみ表示） */}
          {isSidebarOpen && (
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <IconButton
                onClick={() => window.open('/manual/index.html', '_blank')}
                size="small"
                aria-label="操作マニュアルを開く"
                sx={{
                  opacity: isSidebarOpen ? 1 : 0,
                  visibility: isSidebarOpen ? 'visible' : 'hidden',
                  transition: 'opacity 0.2s ease, visibility 0.2s ease',
                }}
              >
                <HelpIcon />
              </IconButton>
            </Box>
          )}
          <IconButton onClick={toggleSidebar} size="small">
            {isSidebarOpen ? <ChevronLeftIcon /> : <MenuIcon />}
          </IconButton>
        </Box>

        {/* サイドバーのコンテンツ（開いているときのみ表示） */}
        <Box
          sx={{
            opacity: isSidebarOpen ? 1 : 0,
            visibility: isSidebarOpen ? 'visible' : 'hidden',
            transition: 'opacity 0.2s ease, visibility 0.2s ease',
            display: 'flex',
            flexDirection: 'column',
            gap: 1,
            flex: 1,
            overflow: 'hidden',
          }}
        >
          <SwitchPageButton target="database" isRunning={isRunning} />
          <NewChatButton createNewChat={createNewChat} isRunning={isRunning} />
          <SettingButton isRunning={isRunning} />
          <ChatList
            chatInfoList={chatInfoList}
            setChatInfoList={setChatInfoList}
            getChatHistory={getChatHistory}
            createNewChat={createNewChat}
            selectedChatId={selectedChatId}
            isRunning={isRunning}
          />
        </Box>
      </Box>

      {/* チャット内容（チャット履歴、入力欄） */}
      <Box
        sx={{
          width: `calc(100vw - ${currentSidebarWidth}px)`,
          transition: 'width 0.3s ease',
          display: 'flex',
          flexDirection: 'column',
          height: '100vh',
        }}
      >
        <Box
          sx={{
            flex: 1,
            width: '100%',
            overflowY: 'auto',
            p: 1,
          }}
        >
          {chatHistory.map((message, i) => (
            <Box key={i} sx={{ width: '100%' }}>
              {message.role === 'user' ? (
                <ChatContentUser message={message} />
              ) : (
                <ChatContentAssistant message={message} />
              )}
            </Box>
          ))}
        </Box>
        <Box sx={{ borderTop: 1, borderColor: 'divider' }}>
          <UserInput
            setChatHistory={setChatHistory}
            setChatInfoList={setChatInfoList}
            isRunning={isRunning}
            setIsRunning={setIsRunning}
          />
        </Box>
      </Box>
    </Stack>
  )
}

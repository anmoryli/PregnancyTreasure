package com.anmory.yunji.mapper;

import com.anmory.yunji.entity.ConversationSummary;
import org.apache.ibatis.annotations.Insert;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Select;

import java.util.List;

@Mapper
public interface ConversationSummaryMapper {

    @Insert("INSERT INTO conversation_summary (conversation_id, user_id, summary_text, created_at) " +
            "VALUES (#{conversationId}, #{userId}, #{summaryText}, NOW())")
    int insert(ConversationSummary summary);

    @Select("SELECT * FROM conversation_summary WHERE user_id = #{userId} ORDER BY created_at DESC LIMIT #{limit}")
    List<ConversationSummary> selectByUserId(int userId, int limit);

    @Select("SELECT COUNT(*) FROM conversation_summary WHERE conversation_id = #{conversationId}")
    long countByConversationId(int conversationId);
}

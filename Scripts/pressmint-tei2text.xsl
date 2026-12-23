<?xml version="1.0"?>
<!-- Transform one PressMint TEI or .ana file to plain text -->
<xsl:stylesheet 
  xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
  xmlns:tei="http://www.tei-c.org/ns/1.0" 
  xmlns="http://www.tei-c.org/ns/1.0"
  exclude-result-prefixes="xsl tei"
  version="2.0">

  <xsl:output method="text"/>
  
  <xsl:import href="pressmint-lib.xsl"/>
  
  <!-- Element corresponds to one line -->
  <xsl:param name="element">p</xsl:param>

  <xsl:template match="/">
    <xsl:message select="concat('INFO: converting ', tei:TEI/@xml:id, ' to text file')"/>
    <xsl:apply-templates select="//tei:text//tei:*[local-name() = $element]"/>
  </xsl:template>
  
  <xsl:template match="tei:text//tei:*[local-name() = $element]">
    <xsl:variable name="text">
      <xsl:apply-templates/>
    </xsl:variable>
    <xsl:if test="not(@xml:id)">
      <xsl:message select="concat('WARN: ', local-name(), ' without ID, first column will be empty!')"/>
    </xsl:if>
    <xsl:value-of select="concat(@xml:id, '&#9;', 
                          normalize-space($text), '&#10;')"/>
  </xsl:template>

  <xsl:template match="tei:text//tei:note">
    <xsl:variable name="text">
      <xsl:value-of select="normalize-space(.)"/>
    </xsl:variable>
    <xsl:value-of select="concat('[[', normalize-space($text), ']]')"/>
  </xsl:template>

  <!-- plain-text file -->
  <xsl:template match="text()">
    <xsl:choose>
      <xsl:when test="normalize-space(.)">
        <xsl:value-of select="."/>
      </xsl:when>
      <!-- Do not want to output space between pc and nobreak lb -->
      <xsl:when test="preceding-sibling::tei:*[1][self::tei:pc][@force] and following-sibling::tei:*[1][self::tei:lb][@break = 'no']"/>
      <!-- Do not want to output space after nobreak lb -->
      <xsl:when test="preceding-sibling::tei:*[1][self::tei:lb][@break = 'no']"/>
      <xsl:otherwise>
        <xsl:value-of select="."/>
      </xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <xsl:template match="tei:pc">
    <xsl:choose>
      <xsl:when test="not(@force)">
        <xsl:message select="concat('ERROR: pc with value ', ., ' in plain-text without @force')"/>
        <xsl:value-of select="normalize-space(.)"/>
        <xsl:if test="not(@join) or @join != 'left'">
          <xsl:text>&#32;</xsl:text>
        </xsl:if>
      </xsl:when>
      <xsl:when test="@force = 'strong'">
        <xsl:value-of select="normalize-space(.)"/>
      </xsl:when>
    </xsl:choose>
  </xsl:template>
  <xsl:template match="tei:lb">
    <xsl:if test="not(@break) or @break = 'yes' ">
      <xsl:text>&#32;</xsl:text>
    </xsl:if>
  </xsl:template>
  
  <!-- .ana file -->
  <xsl:template match="tei:s[tei:w | tei:pc]//text()"/>
  <xsl:template match="tei:s//tei:w | tei:s//tei:pc">
    <!--xsl:message select="concat('DEBUG2: ', local-name())"/-->
    <xsl:variable name="norm-token">
      <xsl:apply-templates mode="norm-token" select="./node()"/>
    </xsl:variable>
    <!-- space normalization fixes indentation inside orthographical tokes -->
    <xsl:value-of select="normalize-space($norm-token)"/>
    <xsl:if test="not(@join = 'right')">
      <xsl:text>&#32;</xsl:text>
    </xsl:if>
  </xsl:template>
  
  <xsl:template match="tei:*">
    <!--xsl:message select="concat('DEBUG: ', local-name())"/-->
    <xsl:apply-templates/>
  </xsl:template>

</xsl:stylesheet>
